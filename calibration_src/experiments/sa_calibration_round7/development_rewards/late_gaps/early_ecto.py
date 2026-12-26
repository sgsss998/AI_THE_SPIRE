from . import early_boss as base,box_ecto
def make_engine():return box_ecto.install(base.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);old=s.project;s.project=lambda f:box_ecto.project(old(f),e)
    return s
