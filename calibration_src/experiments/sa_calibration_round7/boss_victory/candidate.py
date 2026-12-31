from .. import first_act_bosses as parent
from .session import BossVictoryMixin


class Setup(BossVictoryMixin,parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class=Setup


def make_engine(**kwargs):
    return parent.configure(Engine(**kwargs))


def make_session(engine=None):
    return parent.make_session(make_engine() if engine is None else engine)
