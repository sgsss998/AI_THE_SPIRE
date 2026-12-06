from . import early_merge as base,box_purses
def make_engine():return box_purses.install(base.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);old=s.project;s.project=lambda f:box_purses.project(old(f),e)
    return s
