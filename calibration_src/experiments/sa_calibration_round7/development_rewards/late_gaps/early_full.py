from . import early_chests as base,wheel_purses
def make_engine():return wheel_purses.install(base.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);old=s.project;s.project=lambda f:wheel_purses.project(old(f),e)
    return s
