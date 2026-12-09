from . import candidate as base,permanent
make_engine=base.make_engine
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    s=base.make_session(engine);last=s.project;project=permanent.observer(engine)
    s.project=lambda f:project(last(f))
    return s
