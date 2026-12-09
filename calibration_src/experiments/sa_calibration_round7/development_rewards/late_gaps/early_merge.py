from . import keys_build as base, menus
from ..encounters import session as encounters,chests
from ..extra import session as extra
def make_engine():return menus.install(chests.install(encounters.install(extra.install(base.make_engine()))))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);old=s.project
    s.project=lambda f:menus.project(encounters.project(extra.project(old(f),e),e),e)
    return s
