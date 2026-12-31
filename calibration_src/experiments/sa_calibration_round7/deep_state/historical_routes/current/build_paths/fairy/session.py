"""Include an optional Fairy in a Bottle while an Awakened One companion or the boss is down."""
from dataclasses import replace
from ...awakened import session as first
from ...awakened.retail import rebirth
from experiments.sa_calibration_round7.shop_range.audit import POT
FIGHT=first.fight
FAIRY=next(i for i,k in POT.items() if k=='FAIRY_POTION')

def belt(frame):
    v=frame.state.vector;slots=[j for j in range(5) if v[17+j]]
    if len(slots)!=1 or v[17+slots[0]]!=FAIRY or slots[0]>=v[16]:return False
    return {i for i in range(60,110) if frame.supported_actions[i]}=={105+slots[0]}

def attach(owner):
    node=owner
    while not isinstance(node,FIGHT.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node)),None)
        if node is None:raise RuntimeError('Missing battle decisions')
    pages=node.pages;previous=pages._publish
    if pages._source is not None or getattr(pages,'_awakened_fairy',False):raise RuntimeError('Install once before reset')
    def publish(frame):
        before=pages._source;out=previous(frame);v=frame.state.vector
        if (before is None or frame.done or frame.page!='DELEGATED' or v[4:9]!=(3,20,9,1,7) or before.state.vector[3:10]!=v[3:10]
            or frame.action_gaps or frame.policy_mask!=frame.supported_actions or out.action_gaps!=('death_boundary_unknown',)
            or any(out.supported_actions) or not belt(frame)):return out
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=frame.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return out
        w=FIGHT.r3.ordinary.observer().inspect(e._source._env)
        if tuple(m['id'] for m in w['rows'])!=first.NAMES:return out
        if w['input']!=1 or w['queue']:return out
        if w['rows'][2]['targetable']:
            pair=first.CHECK(frame,w)
            if not pair or pair[1]:return out
            unavailable=set(pair[0])
        else:unavailable=rebirth.paused(frame,w)
        if not unavailable:return out
        if not FIGHT.checked_bindings(frame,raw,e._source._env,unavailable,False):return out
        values=list(out.state.vector)
        for j in unavailable-{2}:
            off=993+52*j
            if before.state.vector[off:off+3]==v[off:off+3]:values[off+10:off+52]=[0]*42
        pages.phase=FIGHT.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(values)),supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish;pages._awakened_fairy=True
    return owner
