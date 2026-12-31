from . import early_full as base,box_boss
def make_engine():return box_boss.install(base.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);old=s.project;s.project=lambda f:box_boss.project(old(f),e)
    return s
