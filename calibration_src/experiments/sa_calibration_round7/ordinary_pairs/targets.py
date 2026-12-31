"""Restore actual hand and belt operations when two or more ordinary enemies have died."""
from dataclasses import replace
from ..ordinary_followup import session as ordinary
from ..death_family import session as family

def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise ordinary.InterfaceMismatch('Missing actual combat publisher')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_r7_multiple_casualties',False):
        raise ordinary.InterfaceMismatch('Install before reset')
    previous=pages._publish
    def publish(frame):
        out=previous(frame)
        if (out.action_gaps not in ((ordinary.PARTIAL,),(ordinary.GAP,)) or pages.phase!=family.r3.phase.CLEAR
                or pages._source is not frame or frame.done or frame.page!='DELEGATED' or frame.action_gaps
                or frame.policy_mask!=frame.supported_actions):
            return out
        engine=pages._backing;raw=engine._raw;env=engine._source._env
        if raw is not engine._source._current or raw.engine_steps!=frame.engine_steps or raw.raw_base[993:1253]!=frame.state.vector[993:1253]:
            return out
        witness=family.r3.ordinary.observer().inspect(env)
        if witness['input']!=1 or witness['queue']:return out
        split=family.casualties(frame,witness)
        if not split:return out
        dead,escaped=split
        if len(dead)<2 or escaped or not family.checked_bindings(frame,raw,env,set(dead),False):return out
        if any(b and not frame.supported_actions[a] for a,b in enumerate(out.supported_actions)):
            raise ordinary.InterfaceMismatch('Existing action is missing from physical combat')
        pages._current=replace(out,supported_actions=frame.supported_actions,policy_mask=frame.supported_actions,action_gaps=())
        return pages._current
    pages._publish=publish;pages._r7_multiple_casualties=True
    return owner
