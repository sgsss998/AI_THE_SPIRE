"""Initialize the one-card selection when a previous choose-many action left a count of 99."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ...combat_edges.last_stops.choices import session as menus

@lru_cache(maxsize=1)
def kernel():
    with TemporaryDirectory() as temp:
        return menus.build(temp,Path(__file__).with_name('selection.cpp'),'_r7_forethought_single')

def trigger(f,engine,action,frame_id,action_version):
    if (f is None or f.done or f.page!='DELEGATED' or type(action) is not int or not 0<=action<10
            or f.frame_id!=frame_id or f.action_version!=action_version or not f.supported_actions[action]):
        return False
    v=f.state.vector
    if v[5:8]!=(20,9,1) or v[1253+6*action:1255+6*action]!=(menus.HAND['FORETHOUGHT'],0):
        return False
    raw=engine._raw
    return (raw is not None and raw is engine._source._current and f.engine_steps==raw.engine_steps
        and raw.choice_metadata['selection']['input_state']==1 and not raw.choice_metadata['selection']['combat_select_active'])

def install(engine):
    if getattr(engine,'_r7_forethought_single',False):
        return engine
    old=engine.step
    def advance(action,*,frame_id,action_version):
        with engine._lock:
            f=engine._current
            if trigger(f,engine,action,frame_id,action_version):
                kernel().prepare(engine._source._env,f.engine_steps,action)
            return old(action,frame_id=frame_id,action_version=action_version)
    engine.step=advance
    engine._r7_forethought_single=True
    return engine

def project(f,engine):
    return f
