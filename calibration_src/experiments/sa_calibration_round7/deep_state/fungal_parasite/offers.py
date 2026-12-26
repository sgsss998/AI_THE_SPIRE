"""Generated potion offers while the Shelled Parasite survives a Fungi Beast death."""
from dataclasses import replace
from ...combat_edges.residual.session import potion_offer
from . import session as fungus
from silent_env.interface import InterfaceMismatch

def attach(owner):
    layer=owner
    while not isinstance(layer,fungus.family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing potion choice owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_parasite_offers',False):raise InterfaceMismatch('Install before reset')
    previous=pages._publish
    def publish(f):
        last=pages._source;action=getattr(pages,'_last_action',None);result=previous(f);v=f.state.vector
        if (last is None or f.done or f.page!='DELEGATED' or last.page!='DELEGATED' or f.action_gaps
            or v[4:8]!=(2,20,9,1) or v[993]!=fungus.PARASITE or v[1045]!=fungus.FUNGI or v[1046]
            or pages._source is not f or f.policy_mask!=f.supported_actions):return result
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return result
        w=fungus.family.r3.ordinary.observer().inspect(e._source._env)
        if w['input']!=2 or w['queue'] or not fungus.corpse(f,w) or not potion_offer(last,action,f,raw,e._source._backend):return result
        out=list(result.state.vector)
        if last.state.vector[1046]==0:
            for i in fungus.fungi.POWER_FIELDS.values():out[1045+i]=0
        pages.phase=fungus.family.r3.phase.CLEAR
        result=replace(result,state=replace(result.state,vector=tuple(out)),supported_actions=f.supported_actions,policy_mask=f.supported_actions,action_gaps=())
        pages._current=result
        return result
    pages._publish=publish;pages._parasite_offers=True
    return owner
