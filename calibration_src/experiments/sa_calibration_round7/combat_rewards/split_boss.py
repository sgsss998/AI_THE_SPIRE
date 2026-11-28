"""Preserve the real physical parent slot across a directly witnessed Slime Boss split."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from ..death_family import session as ordinary

S=ordinary.MONSTERS
PARENT=S['SLIME_BOSS']+1
CHILDREN=(S['SPIKE_SLIME_L']+1,S['ACID_SLIME_L']+1)
INVALID=S['INVALID']+1
SPLIT_INTENT=ordinary.schema()['enums']['Intent']['UNKNOWN']+1
ROWS=ordinary.r3.ordinary.rows


def split_receipt(before,frame,prior,action):
    a,b=before.state.vector,frame.state.vector
    if (before.done or before.page!='DELEGATED' or frame.page!='DELEGATED' or a[3:10]!=b[3:10]
            or a[6:8]!=(9,1) or b[5]!=20 or not (before.engine_steps<=frame.engine_steps<=before.engine_steps+1)):
        return None
    r=ROWS(b);z=ROWS(a)
    if (tuple(x[0] for x in r)!=(CHILDREN[0],INVALID,CHILDREN[1],0,0) or
            r[1][:7]!=(INVALID,0,0,0,1,0,0) or any(r[1][7:]) or
            any(x[1]<=0 or x[4:7]!=(0,0,1) for x in (r[0],r[2]))):
        return None
    identity=(b[3:6],r[0][2],r[2][2])
    if prior and prior[0]==identity and tuple(x[0] for x in z)==(CHILDREN[0],INVALID,CHILDREN[1],0,0):
        return prior
    if (action!=170 or not before.supported_actions[170] or frame.engine_steps!=before.engine_steps+1
            or b[902]!=a[902]+1 or z[0][0]!=PARENT or any(x[0] for x in z[1:])
            or z[0][1]!=r[0][1] or z[0][1]!=r[2][1] or z[0][1]!=r[0][2] or z[0][1]!=r[2][2]
            or not 0<z[0][1]<=z[0][2]//2 or z[0][4:7]!=(0,0,1) or z[0][7]!=SPLIT_INTENT):
        return None
    return identity,(PARENT,0,z[0][2],0,1,0,0,*z[0][7:10],*([0]*42))


def attach(owner):
    node=owner
    while not isinstance(node,ordinary.r3.TransitionSession):
        node=vars(node).get('delegate',vars(node).get('base'))
        if node is None:raise InterfaceMismatch('Missing physical battle adapter')
    pages=node.pages
    if node._frame is not None or hasattr(pages,'_split_boss_checked'):raise InterfaceMismatch('Attach before an episode')
    previous=pages._publish
    def publish(frame):
        before=pages._source
        old=getattr(pages,'_split_boss_row',None)
        result=previous(frame)
        pages._split_boss_row=None
        if before is None:return result
        trace=split_receipt(before,frame,old,getattr(pages,'_last_action',None))
        if trace is None:return result
        e=pages._backing;raw=e._source._current;core=e._source._env
        if raw is not e._raw or raw.engine_steps!=frame.engine_steps or frame.state.vector[993:1253]!=raw.raw_base[993:1253]:
            return result
        w=ordinary.r3.ordinary.observer().inspect(core)
        physical=w['rows']
        if (w['physical_order']!=[0,-1,2] or w['alive']!=2 or len(physical)!=3 or w['steps']!=frame.engine_steps
                or [m['id'] for m in physical]!=['SPIKE_SLIME_L','INVALID = 0','ACID_SLIME_L']
                or any(m['half_dead'] or m['escaping'] or m['will_escape'] for m in physical)
                or any((m['hp'],m['max'],m['block'])!=z[1:4] for m,z in zip(physical,ROWS(frame.state.vector)))
                or [m['targetable'] for m in physical]!=[True,False,True]):
            return result
        values=list(result.state.vector);values[1045:1097]=trace[1]
        pages._split_boss_row=trace
        result=replace(result,state=replace(result.state,vector=tuple(values)))
        if (not frame.done and w['in_battle'] and w['undecided'] and not w['over'] and
                not any(w[k] for k in ('card_queue','end_queued','turn_ended','has_horn','has_specimen')) and
                frame.policy_mask==frame.supported_actions and not frame.action_gaps):
            hand=w['input']==2 and raw.hand_order.active
            normal=w['input']==1 and not w['queue']
            if (normal or hand) and ordinary.checked_bindings(frame,raw,core,{1},hand):
                gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
                pages.phase=ordinary.r3.phase.CLEAR
                result=replace(result,supported_actions=frame.supported_actions,policy_mask=None if gaps else frame.policy_mask,action_gaps=gaps)
        pages._current=result
        return result
    pages._split_boss_checked=True
    pages._publish=publish
    return owner
