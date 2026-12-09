from . import current_survey as base,coin_escape,box_ecto
def make_engine():return coin_escape.install(box_ecto.install(base.make_engine()))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);old=s.project;s.project=lambda f:coin_escape.project(box_ecto.project(old(f),e),e)
    return s
