"""Choose a Big Fish box using the original curse-before-charm ordering for existing inventories."""
from functools import wraps
from numbers import Integral
from silent_env.runtime import StaleFrameError
from experiments.box_omamori193 import session as original
from ..event_results.session import relics, OMAMORI


def install(engine):
    source = engine._source
    previous = source.step
    if source._current is not None or not source.ordered_fish_bound:
        raise ValueError("The base event executor must be installed before reset")

    @wraps(previous)
    def submit(action, *, frame_id):
        with source._lock:
            frame = source._current
            if (not isinstance(action,Integral) or isinstance(action,bool) or action!=112 or frame is None
                    or original.box_offer(frame) or frame.raw_base[4:10]!=(1,20,1,0,3,original.IDS["Big Fish"]+1)
                    or not 1<=frame.raw_base[23]<40 or OMAMORI in dict(relics(frame.raw_base))):
                return previous(action,frame_id=frame_id)
            if frame.frame_id!=frame_id or source._env.steps!=frame.engine_steps:
                raise StaleFrameError("Expired box selection")
            bindings = [b for b in frame.bindings if b.policy_id==action]
            if len(bindings)!=1 or (bindings[0].simulator_id,bindings[0].operation,bindings[0].choice_row)!=(83,"choose_event_option",2):
                return previous(action,frame_id=frame_id)
            choices = frame.choice_metadata["selection"]["reviewed_public_event"]
            eligible = (frame.choice_metadata["packet_sha256"]==frame.packet_sha256 and choices["event_id"]==original.IDS["Big Fish"]
                and choices["phase"]==0 and tuple(choices["choice_slots"])==(0,1,2) and frame.backend_mask[83]
                and frame.raw_base[334:340]==(8,2,0,0,0,1) and source._env.is_valid(83)
                and all(getattr(source,k) is None for k in ("commit","grid_page","shop_grid","previous_origin")))
            if not eligible:
                return previous(action,frame_id=frame_id)
            trial = source._env.clone()
            original.require(trial.step(83), "Box preview failed")
            before = relics(frame.raw_base)
            post = relics(trial.observe())
            if len(post)!=len(before)+1 or post[-1][0]!=OMAMORI:
                return previous(action,frame_id=frame_id)
            fixed = original.kernel()
            verified = source._env.clone()
            original.require(fixed.choose_box(verified,frame.engine_steps),"Failed to verify the charm order")
            revised = tuple(verified.observe())
            original.require(relics(revised)==before+((OMAMORI,3),),"New charm must have both uses")
            original.require(fixed.choose_box(source._env,frame.engine_steps) and source._env.steps==frame.engine_steps+1
                and tuple(source._env.observe())==revised, "Live box differs from verified original order")
            source._current = None
            return source._capture()
    source.step = submit
    return engine
