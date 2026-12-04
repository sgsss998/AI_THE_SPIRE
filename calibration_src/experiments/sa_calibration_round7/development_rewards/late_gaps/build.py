from ..encounters import build as base
from . import menus,keys
def make_engine():return menus.install(keys.install(base.make_engine()))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);old=s.project;s.project=lambda f:menus.project(keys.project(old(f),e),e)
    return s
