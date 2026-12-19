from .. import shrine_choices as parent
from .session import ShiftedSmithMixin


class Engine(ShiftedSmithMixin,parent.Engine):
    pass


def make_engine(*,neow_curse_timing='settled'):
    return parent.configure(Engine(neow_curse_timing=neow_curse_timing))


def make_session(engine=None):
    return parent.make_session(make_engine() if engine is None else engine)
