"""Carry verified poison and on-hit receipts through the next real combat input."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..last_stops import session as prior

base=prior.base
FUNGUS=base.MONSTERS['FUNGI_BEAST']+1
STATUS=base.STATUS
DAGGER,PREDATOR,STRIKE=(base.schema()['enums']['CardId'][c]+1 for c in ('DAGGER_THROW','PREDATOR','STRIKE_GREEN'))
CHECK=_local_dependencies(base.casualties,VICTIMS=base.VICTIMS|{'FUNGI_BEAST'},
                         RESIDUAL=base.RESIDUAL|{'SPORE_CLOUD','ANGRY'})


def receipt(a,b,i,j,aid,old):
    if a[i]!=b[i] or a[i+2]!=b[i+2] or b[i+1]!=0 or not b[i+4]:return None
    if a[i+1]==0:return old
    if (aid==170 and a[i]==FUNGUS and b[902]==a[902]+1 and 0<a[i+1]<=a[i+prior.POISON]
            and b[i+prior.POISON]==a[i+prior.POISON]-1 and a[i+prior.SPORE]==b[i+prior.SPORE]==2
            and a[prior.previous.VULN]==0 and b[prior.previous.VULN]==2):
        return ('spore',int(b[902]),2)
    if not isinstance(aid,int) or not 10<=aid<60 or aid//10-1!=j or a[902]!=b[902] or a[i+3]:return None
    cid=a[1253+6*(aid%10)]
    if (cid in (DAGGER,STRIKE) and a[i] in {base.MONSTERS[v]+1 for v in prior.LICE}
            and a[i+prior.CURL]>0 and b[i+prior.CURL]==0 and b[i+3] in (0,a[i+prior.CURL])):
        return ('curl',int(b[902]),int(a[i+prior.CURL]))
    p,s=STATUS['ANGRY'],STATUS['STRENGTH']
    if (cid==PREDATOR and a[i]==base.MONSTERS['MAD_GREMLIN']+1 and a[i+p]==b[i+p]>0
            and b[i+s]==a[i+s]+a[i+p]):
        return ('angry',int(b[902]),int(a[i+s]))
    return None


def attach(owner):
    node=owner
    while not isinstance(node,base.r3.TransitionSession):
        node=next((v for k,v in vars(node).items() if k in ('delegate','base','owner','_owner')),None)
        if node is None:raise base.r3.InterfaceMismatch('Missing combat state owner')
    pages=node.pages
    if pages._source is not None or getattr(pages,'_r7_turn_receipts',False):raise base.r3.InterfaceMismatch('Attach before reset')
    publish=pages._publish
    proofs={}
    def wrapped(frame):
        nonlocal proofs
        before=pages._source;aid=getattr(pages,'_last_action',None);result=publish(frame);b=frame.state.vector
        if (before is None or before.done or frame.done or not b[7] or before.state.vector[3:8]!=b[3:8]
                or frame.page!='DELEGATED' or before.page!='DELEGATED'):
            proofs={};return result
        e=pages._backing;raw=e._raw
        if (raw is not e._source._current or raw.engine_steps!=frame.engine_steps or raw.raw_base[993:1253]!=b[993:1253]
                or pages._source is not frame):
            proofs={};return result
        a=before.state.vector
        proofs={j:proof for j,i in enumerate(range(993,1253,52)) if b[i+4] and
                (proof:=receipt(a,b,i,j,aid,proofs.get(j)))}
        if not proofs:return result
        if (frame.action_gaps or frame.policy_mask!=frame.supported_actions or not any(frame.supported_actions)):
            return result
        w=base.r3.ordinary.observer().inspect(e._source._env)
        projected=list(b);actors=[dict(m) for m in w['rows']]
        for j,m in enumerate(actors):
            if m['targetable'] or m['escaping']:continue
            kind,turn,amount=proofs.get(j,(None,None,0));i=993+52*j
            if m['id']=='FUNGI_BEAST' and kind!='spore':return result
            if 'ANGRY' in m['powers'] and kind!='angry':return result
            if kind=='curl':
                if m['block'] not in (0,amount):return result
                m['block']=projected[i+3]=0
        validated=CHECK(replace(frame,state=replace(frame.state,vector=tuple(projected))),dict(w,rows=actors))
        if not validated:return result
        hand=w['input']==2 and raw.hand_order.active
        fixed=w['input']==1 and not w['queue']
        if not (hand or fixed) or not base.checked_bindings(frame,raw,e._source._env,set(sum(validated,[])),hand):return result
        if pages.phase==base.r3.phase.UNKNOWN:
            if hand and raw.choice_metadata['selection']['task_name']!='DISCARD':return result
            pages.phase=base.r3.phase.CLEAR
            partial=hand and bool(raw.hand_order.selected)
            result=replace(result,supported_actions=frame.supported_actions,policy_mask=None if partial else frame.policy_mask,
                           action_gaps=('additional_hand_replacement_unverified',) if partial else frame.action_gaps)
        v=list(result.state.vector)
        for j,(kind,turn,amount) in proofs.items():
            i=993+52*j
            if kind=='curl':v[i+3]=0
            if b[902]!=turn:v[i+10:i+52]=[0]*42
            elif kind=='curl':v[i+prior.CURL]=amount
            elif kind=='angry':v[i+STATUS['STRENGTH']]=amount
        pages._current=replace(result,state=replace(result.state,vector=tuple(v)))
        return pages._current
    pages._publish=wrapped;pages._r7_turn_receipts=True
    return owner
