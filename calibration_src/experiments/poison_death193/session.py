"""Project a single ordinary poisoned casualty only after the existing game reaches another decision."""
from dataclasses import replace
from experiments.compact_transitions193 import TransitionSession
from experiments.ordinary_targeting193 import session as ordinary
from experiments.public_hand_fees.session import SUFFIX
from experiments.runtime_death_boundary import session as old
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema

FEATURE='+settled-poisoned-ordinary-target-v1'
GAP='poison_death_other_actions_unverified'
RIDS=schema()['enums']['RelicId']
SAFE_RELICS={RIDS[x]+1 for x in ('RING_OF_THE_SNAKE','NEOWS_LAMENT')}
NEUTRALIZE=ordinary.CARDS['NEUTRALIZE']+1
POISON=18

def identity(b,v):
    indices=[i for i,m in enumerate(b['rows']) if m['hp']==0]
    if len(indices)!=1:return None
    j,=indices;m=b['rows'][j];p=m['powers'].get('POISON')
    if not isinstance(p,int) or p<=0 or ordinary.rows(v)[j][POISON]!=p:return None
    # Validate the full old rule after independently checking the one added field.
    rows=list(b['rows']);rows[j]={**m,'powers':{k:n for k,n in m['powers'].items() if k!='POISON'}}
    public=list(v);public[993+52*j+POISON]=0
    desc=ordinary.describe({**b,'rows':rows},tuple(public))
    if desc is None:return None
    return j,desc[1],p

def entry(previous,frame,action,j,p):
    before,after=previous.state.vector,frame.state.vector
    a,b=ordinary.rows(before)[j],ordinary.rows(after)[j]
    if (before[3:10]!=after[3:10] or not 1<=before[23]<=2 or before[23]!=after[23]
            or before[32:112]!=after[32:112] or any(before[i] not in SAFE_RELICS for i in range(32,32+2*int(before[23]),2))
            or a[:1]+a[2:3]!=b[:1]+b[2:3] or not a[1]>0 or a[4:7]!=(0,0,1)
            or a[POISON]<=0 or any(x for i,x in enumerate(a[10:],10) if i not in (18,21,23,27))
            or any((u[0],u[2])!=(v[0],v[2]) for u,v in zip(ordinary.rows(before),ordinary.rows(after)))
            or type(action)!=int or not previous.supported_actions[action]):return None
    if action==170:
        if not (before[902]+1==after[902] and a[POISON]>=a[1] and a[POISON]==p+1
                and all(not x for i,x in enumerate(before[910:993],910) if i!=912)):return None
        return 'end_turn_lethal_poison'
    if (10<=action<60 and action//10-1==j and before[902]==after[902] and before[1253+6*(action%10)] in (ordinary.STRIKE,NEUTRALIZE)
        and (a[POISON]==p) and all(x[1]==y[1] for k,(x,y) in enumerate(zip(ordinary.rows(before),ordinary.rows(after))) if k!=j)):
        return 'direct_card_with_residual_poison'
    return None

class SettledSession(ordinary.SettledSession):
    def _clear_memory(self):
        super()._clear_memory();self._poison_receipt=None
    def _publish(self,frame):
        previous=self._source;prior=self._poison_receipt;f=super()._publish(frame);self._poison_receipt=None
        if self.phase==old.UNKNOWN and previous is not None and frame.page=='DELEGATED' and not frame.done and not frame.action_gaps:
            evidence=self._resolve(previous,frame,prior)
            if evidence is not None:
                j,receipt,bits=evidence;v=list(frame.state.vector)
                for k in (18,21,23):v[993+52*j+k]=0
                self._poison_receipt=receipt;self.phase=old.CLEAR
                f=replace(f,state=replace(f.state,vector=tuple(v)),supported_actions=bits,policy_mask=None,action_gaps=(GAP,))
        f=replace(f,state=replace(f.state,state_version=f.state.state_version.removesuffix(SUFFIX)+FEATURE+SUFFIX));self._current=f
        return f
    def _resolve(self,previous,frame,prior):
        src=self._backing._source;raw=src._current;base=self._backing._current;v=frame.state.vector
        if (self._parent._current is not frame or raw is None or raw is not self._backing._raw or not v[7]
            or v[4:6]!=(1,20) or previous.page!='DELEGATED' or previous.done or previous.state.vector[3:8]!=v[3:8]
            or v!=base.state.vector or tuple(raw.raw_base[993:1253])!=v[993:1253] or raw.engine_steps!=base.engine_steps or raw.engine_steps!=frame.engine_steps):return None
        b=ordinary.observer().inspect(src._env);result=identity(b,v)
        if result is None or b['steps']!=raw.engine_steps:return None
        j,mark,p=result
        if ordinary.rows(previous.state.vector)[j][1]>0:
            source=entry(previous,frame,self._last_action,j,p)
            if source is None:return None
            receipt=mark,p,source
        else:
            if prior is None or prior[:2]!=(mark,p):return None
            receipt=prior
        bits=ordinary.supported(frame,j,len(b['rows']))
        if bits is None:return None
        return j,receipt,bits

def attach(session):
    owner=session;seen=set()
    while not isinstance(owner,TransitionSession):
        if id(owner) in seen or not hasattr(owner,'delegate'):raise InterfaceMismatch('Missing death settlement')
        seen.add(id(owner));owner=owner.delegate
    if type(owner.pages) is not ordinary.SettledSession or owner._frame is not None or owner.pages._current is not None:
        raise InterfaceMismatch('Expected a fresh ordinary-target session')
    owner.pages=SettledSession(delegate=owner.pages._parent,backing=owner.backing);return session
