"""Bind purge menus to the actual wheel outcome and all removable physical deck positions."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...death_family.thief_rewards.observation.build import build
from ...deep_events.wheel_relics import session as wheel
from ..event_deck_selection import session as physical
from ...shop_range.followup.effects import Sequence

@lru_cache
def probe():
    with TemporaryDirectory() as folder:return build(folder,Path(__file__).with_name('phase.cpp'),'_registered_wheel_phase')

def present(f,e):
    if not (f and not f.done and f.page=='DELEGATED' and f.state.vector[4] in (2,3)
            and f.state.vector[5:10]==(20,1,0,3,wheel.WHEEL) and f.state.vector[322:328]==(8,0,0,0,0,1)
            and not any(f.state.vector[17:22]) and e._raw is e._source._current and f.engine_steps==e._raw.engine_steps
            and physical.grid.bound(e._raw) and {i for i,x in enumerate(f.supported_actions) if x}=={110}):
        return -1
    raw=e._raw
    if sum(1 for b in raw.bindings if (b.policy_id,b.operation,b.simulator_id,b.choice_row)==(110,'choose_event_option',81,0))!=1 or not raw.backend_mask[81]:return -1
    actual,prize=probe().phase(e._source._env)
    if (actual,prize)==(1,4):return 2
    if actual==0:
        words=wheel.words(wheel.observer().audit(e._source._env)['all_rng'][6])
        if Sequence(words).integer(6)==4:return 0
    return -1

def origin(e,f,a):
    if a==110 and present(f,e)==2:return 'WHEEL_OF_CHANGE',4
    return None

def grid_page(e,p,phase):
    f=physical.page(e,p,phase)
    if phase=='LEAVE':
        v=list(f.state.vector);v[2968:3114]=[2,3]+[0]*144
        e._current=replace(f,state=replace(f.state,vector=tuple(v)))
    return e._current

install=_local_dependencies(physical.install,origin=origin,page=grid_page)

def phase(f,stage):
    v=list(f.state.vector);v[2968:3114]=[2,stage]+[0]*144
    if stage==2:v[2970]=128;v[2978]=1
    return replace(f,page=('WHEEL_REMOVE_PLAY','WHEEL_REMOVE_SPIN','WHEEL_REMOVE_PRIZE')[stage],
                   state=replace(f.state,vector=tuple(v)))
