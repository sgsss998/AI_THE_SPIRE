"""Bind both live targets after one or both Cultists die beside the live Awakened One."""
from dataclasses import replace
from .....death_family import session as fight
from ....city_parties.session import inspector
from ..discard import session as grids
NAMES=('CULTIST','CULTIST','AWAKENED_ONE')
CHECK=inspector(NAMES,('CULTIST',))
def attach(owner):
    node=owner
    while not isinstance(node,fight.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node)),None)
        if node is None:raise RuntimeError('Missing combat decision owner')
    pages=node.pages;previous=pages._publish
    if pages._source is not None:raise RuntimeError('Install before reset')
    def publish(f):
        before=pages._source;out=previous(f);v=f.state.vector
        if (before is None or f.done or f.page!='DELEGATED' or v[4:9]!=(3,20,9,1,7) or before.state.vector[3:10]!=v[3:10]
            or f.action_gaps or f.policy_mask!=f.supported_actions or out.action_gaps!=('death_boundary_unknown',)
            or any(out.supported_actions) or any(v[17:22])):return out
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return out
        w=fight.r3.ordinary.observer().inspect(e._source._env)
        if tuple(x['id'] for x in w['rows'])!=NAMES or not w['rows'][2]['targetable']:return out
        pair=CHECK(f,w)
        if not pair or pair[1]:return out
        dead=set(pair[0]);hand=w['input']==2 and raw.hand_order.active
        if hand:
            if not grids.menu(e,f,raw) or not 0<=w['queue']<=3:return out
        elif w['input']!=1 or w['queue'] or not fight.checked_bindings(f,raw,e._source._env,dead,False):return out
        values=list(out.state.vector)
        for j in dead:
            off=993+52*j
            if before.state.vector[off:off+3]==v[off:off+3]:values[off+10:off+52]=[0]*42
        pages.phase=fight.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(values)),supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
