"""Keep Ranwid's room active until a map path actually enters the next room."""
from dataclasses import replace
from numbers import Integral
from uuid import uuid4
from ...grids import session as grid

EVENT = grid.EVENT['WE_MEET_AGAIN']
LEAVE = 'R7_WE_MEET_AGAIN_LEAVE'

def potion_action(action):
    return 70 <= action < 110 or 213 <= action < 223

def mask_without_bottles(mask):
    if mask is None:
        return None
    return tuple(bool(enabled) and not potion_action(i) for i,enabled in enumerate(mask))

def map_view(physical):
    values = list(physical.state.vector)
    values[9] = EVENT
    return replace(physical, frame_id=str(uuid4()), state=replace(physical.state, vector=tuple(values)),
                   supported_actions=mask_without_bottles(physical.supported_actions),
                   policy_mask=mask_without_bottles(physical.policy_mask))

def leave_view(physical):
    values = list(physical.state.vector)
    values[6] = 1
    values[9] = EVENT
    values[322:706] = [8,0,0,0,0,1] + [0]*378
    values[1769] = 1
    values[2683:2748] = [2] + [0]*64
    values[2968:3114] = [2,1] + [0]*144
    mask = tuple(i==110 for i in range(len(physical.supported_actions)))
    return replace(physical, frame_id=str(uuid4()), page=LEAVE, state=replace(physical.state,vector=tuple(values)),
                   supported_actions=mask,policy_mask=mask,action_gaps=())

def event_choice(frame,raw,action):
    if (frame.done or frame.page!='DELEGATED' or frame.engine_steps!=raw.engine_steps
            or frame.state.vector[6:10]!=(1,0,3,EVENT) or raw.raw_base[6:10]!=(1,0,3,EVENT)
            or not isinstance(action,Integral) or not 110<=action<170 or not frame.supported_actions[action]):
        return False
    options=[b for b in raw.bindings if b.operation=='choose_event_option']
    if [b.policy_id for b in options]!=list(range(110,110+len(options))):
        return False
    match=[b for b in options if b.policy_id==action]
    if len(match)!=1:
        return False
    binding=match[0]
    slot=binding.choice_row
    if not 0<=slot<64 or binding.simulator_id!=81+slot or not raw.backend_mask[binding.simulator_id]:
        return False
    # A disabled option leaves a physical hole. Public buttons number the remaining choices.
    start=322+6*slot
    return frame.state.vector[start:start+6]==raw.raw_base[start:start+6]==(8,slot,0,0,0,1)

def install(engine):
    if getattr(engine,'_ranwid_room_controls',False):
        return engine
    previous=engine.step
    active=None
    def advance(action,*,frame_id,action_version):
        nonlocal active
        with engine._lock:
            current=engine._current
            if active is not None and current is active[0]:
                view,physical,raw=active
                if frame_id!=view.frame_id or raw is not engine._raw or raw is not engine._source._current or raw.engine_steps!=engine._source._env.steps:
                    raise grid.StaleFrameError('Expired Ranwid room')
                if action_version!=view.action_version:
                    raise grid.InterfaceMismatch('Different Ranwid room action coordinates')
                if (isinstance(action,bool) or not isinstance(action,Integral) or not 0<=action<len(view.supported_actions)
                        or not view.supported_actions[action]):
                    raise grid.UnverifiedSemanticsError('Unavailable action in Ranwid room')
                if view.page==LEAVE:
                    view=map_view(physical)
                    active=(view,physical,raw)
                    engine._current=view
                    return view
                # Map choices remain bound to the actual underlying room and its source token.
                engine._current=physical
                try:
                    out=previous(action,frame_id=physical.frame_id,action_version=action_version)
                except Exception:
                    if engine._current is physical:
                        engine._current=view
                    raise
                active=None
                return out
            active=None
            raw=engine._raw
            known=current is not None and raw is engine._source._current and event_choice(current,raw,action)
            out=previous(action,frame_id=frame_id,action_version=action_version)
            if not known or out.done or out.page!='DELEGATED':
                return out
            v=out.state.vector
            fresh=engine._raw
            if (v[3:6]!=current.state.vector[3:6] or v[6:10]!=(5,0,3,0) or fresh is not engine._source._current
                    or out.engine_steps!=raw.engine_steps+1 or out.engine_steps!=fresh.engine_steps
                    or v[:24]!=fresh.raw_base[:24]):
                return out
            view=leave_view(out)
            engine._current=view
            active=(view,out,fresh)
            return view
    engine.step=advance
    engine._ranwid_room_controls=True
    return engine

def project(frame,engine):
    return frame
