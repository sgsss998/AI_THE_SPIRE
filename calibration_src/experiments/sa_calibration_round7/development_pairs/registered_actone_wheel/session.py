"""First-act wheel purge for a live wheel, the actual prize, empty bottle slots and a bound card grid."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_wheel_removal import session as old

def present(f,e):
    if not f or f.done or f.page!='DELEGATED' or f.state.vector[4:10]!=(1,20,1,0,3,old.wheel.WHEEL):
        return -1
    raw=e._raw
    if (raw is not e._source._current or f.engine_steps!=raw.engine_steps or not old.physical.grid.bound(raw)
            or raw.raw_base[4:10]!=f.state.vector[4:10] or any(raw.raw_base[17:22]) or any(f.state.vector[17:22])
            or {i for i,on in enumerate(f.supported_actions) if on}!={110} or not raw.backend_mask[81]
            or f.state.vector[322:328]!=(8,0,0,0,0,1)):
        return -1
    if sum((b.policy_id,b.operation,b.simulator_id,b.choice_row)==(110,'choose_event_option',81,0) for b in raw.bindings)!=1:return -1
    phase,awarded=old.probe().phase(e._source._env)
    if phase==1:return 2 if awarded==4 else -1
    if phase==0:
        current=old.wheel.words(old.wheel.observer().audit(e._source._env)['all_rng'][6])
        if old.Sequence(current).integer(6)==4:return 0
    return -1

origin=bind(old.origin,present=present)
install=bind(old.physical.install,origin=origin,page=old.grid_page)
phase=old.phase
