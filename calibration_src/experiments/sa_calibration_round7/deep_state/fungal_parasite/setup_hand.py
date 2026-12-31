"""Reuse the verified Setup card bindings after a City fungal death."""
from dataclasses import replace
from ...hand_edges.session import controls
from . import session as fungus
from silent_env.interface import InterfaceMismatch

def attach(owner):
    layer=owner
    while not isinstance(layer,fungus.family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing Setup decision owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_parasite_setup',False):raise InterfaceMismatch('Install before reset')
    previous=pages._publish
    def publish(f):
        last=pages._source;result=previous(f);v=f.state.vector
        if (last is None or f.done or f.page!='SETUP_HAND' or last.page not in ('DELEGATED','SETUP_HAND')
            or v[4:8]!=(2,20,9,1) or v[993]!=fungus.PARASITE or v[1045]!=fungus.FUNGI or v[1046]
            or pages._source is not f or last.state.vector[3:6]!=v[3:6]):return result
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return result
        w=fungus.family.r3.ordinary.observer().inspect(e._source._env)
        if w['input']!=2 or not fungus.corpse(f,w) or not controls(e,f,raw):return result
        full=not any(v[17:22]);out=list(result.state.vector)
        if last.state.vector[1046]==0:
            for i in fungus.fungi.POWER_FIELDS.values():out[1045+i]=0
        pages.phase=fungus.family.r3.phase.CLEAR
        result=replace(result,state=replace(result.state,vector=tuple(out)),supported_actions=f.supported_actions,
                       policy_mask=f.supported_actions if full else None,action_gaps=() if full else ('setup_potion_controls_unverified',))
        pages._current=result
        return result
    pages._publish=publish;pages._parasite_setup=True
    return owner
