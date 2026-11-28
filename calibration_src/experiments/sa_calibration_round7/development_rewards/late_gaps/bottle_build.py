from . import build as base,elite_bottle
def make_engine():return elite_bottle.install(base.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);p=s.project;s.project=lambda f:elite_bottle.project(p(f),e)
    return s
