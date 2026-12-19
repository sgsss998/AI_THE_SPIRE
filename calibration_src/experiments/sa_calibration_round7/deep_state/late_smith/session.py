"""Offer the same card-specific Smith controls at standard late-act campfires."""
from types import MethodType
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...smith_shift import session as smith

def quote(engine,frame,raw,action):
    if action!=111 or not frame or frame.done or frame.page!='DELEGATED' or raw is not engine._source._current or not smith.bound(raw):return False
    v=frame.state.vector
    return (v[4] in (2,3,4) and v[5:9]==(20,7,0,2) and v[328:334]==(10,1,0,0,0,1)
            and frame.supported_actions[111] and raw.backend_mask[82] and raw.engine_steps==frame.engine_steps
            and any((x.policy_id,x.simulator_id,x.choice_row,x.operation)==(111,82,1,'choose_rest_option') for x in raw.bindings))

def install(engine):
    previous=engine.step;ordinary_return=engine._return_shifted
    back=_local_dependencies(smith.ShiftedSmithMixin._return_shifted,quoted=lambda e,f,r,_:quote(e,f,r,111))
    late=None
    def restore(_engine,p,f):
        nonlocal late
        if p is not late:return ordinary_return(p,f)
        state=back(engine,p,f);late=None;return state
    engine._return_shifted=MethodType(restore,engine)
    def step(action_id,*,frame_id,action_version):
        nonlocal late
        with engine._lock:
            before=engine._current;opening=quote(engine,before,engine._raw,action_id)
            if opening:
                clone=engine._source._env.clone();cards=smith.current_deck(engine)
            after=previous(action_id,frame_id=frame_id,action_version=action_version)
            if not opening or after.page!='GRID_UNVERIFIED':return after
            v,w=before.state.vector,after.state.vector
            if (v[:6]!=w[:6] or v[12:26]!=w[12:26] or v[32:322]!=w[32:322] or before.engine_steps+1!=after.engine_steps
                    or smith.current_deck(engine)!=cards):return after
            slots=smith.positions(engine,after,engine._raw,cards,3)
            if not slots:return after
            late=smith.Picker(3,'REST',before,after,engine._raw,cards,slots,tuple(range(len(slots))))
            engine._r7_picker=engine._shifted_grid=late;engine._shifted_fire=clone
            return engine._r7_grid_list(late)
    engine.step=step
    return engine
