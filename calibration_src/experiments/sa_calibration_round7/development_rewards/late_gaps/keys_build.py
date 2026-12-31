from ...deep_state.box_rewards import with_implant as base
from . import keys

def make_engine():return keys.install(base.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);previous=s.project;s.project=lambda f:keys.project(previous(f),e)
    return s
