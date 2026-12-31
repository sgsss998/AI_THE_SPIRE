"""Recover complete combat choices when the older corpse adapter kept only strikes and End."""
from dataclasses import replace

from experiments.ordinary_targeting193.session import PARTIAL
from experiments.poison_death193.session import GAP
from silent_env.interface import InterfaceMismatch
from ..death_family import session as family


def attach(owner):
    layer = owner
    while not isinstance(layer, family.r3.TransitionSession):
        layer = next((vars(layer)[key] for key in ("delegate","base","owner") if key in vars(layer)), None)
        if layer is None:
            raise InterfaceMismatch("Missing combat settlement")
    pages = layer.pages
    if layer._frame is not None or getattr(pages,"_ordinary_complete",False):
        raise InterfaceMismatch("Attach once before opening the game")
    publish = pages._publish

    def apply(frame):
        out = publish(frame)
        if out.action_gaps not in ((PARTIAL,), (GAP,)):
            return out
        backing = pages._backing
        raw = backing._raw
        values = frame.state.vector
        if (pages._source is not frame or pages.phase!=family.r3.phase.CLEAR or frame.done
                or frame.page!="DELEGATED" or frame.action_gaps or frame.policy_mask!=frame.supported_actions
                or raw is not backing._source._current or raw.engine_steps!=frame.engine_steps
                or raw.raw_base[993:1253]!=values[993:1253]):
            return out
        env = backing._source._env
        actors = family.r3.ordinary.observer().inspect(env)
        if actors["input"]!=1 or actors["queue"]:
            return out
        separated = family.casualties(frame,actors)
        if not separated:
            return out
        dead, escaped = separated
        if len(dead)!=1 or escaped or not family.checked_bindings(frame,raw,env,set(dead),False):
            return out
        if any(bit and not frame.supported_actions[i] for i,bit in enumerate(out.supported_actions)):
            raise InterfaceMismatch("An earlier combat action disappeared")
        # Keep the normalized original-game corpse powers. Restore only bindings
        # that still identify a usable card/bottle and an exact living target.
        pages._current = replace(out,supported_actions=frame.supported_actions,
                                 policy_mask=frame.supported_actions,action_gaps=())
        return pages._current

    pages._publish = apply
    pages._ordinary_complete = True
    return owner
