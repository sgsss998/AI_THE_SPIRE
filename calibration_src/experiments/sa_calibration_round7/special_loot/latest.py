"""Integrate the independently verified special drops with the frozen Act I boss routes."""
from dataclasses import replace
from .. import first_act_bosses as parent
from .session import SpecialLootMixin
from .smoke import SmokeLootMixin

TAG='+special-reward-choices-v1'


class Setup(SmokeLootMixin,SpecialLootMixin,parent.Setup):pass


class Engine(parent.Engine):setup_class=Setup


def make_engine(**kwargs):return parent.configure(Engine(**kwargs))


class Session(parent.Session):
    @staticmethod
    def stamp(frame):
        f=parent.Session.stamp(frame)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.assemble(engine),engine)


def interface_signature():
    return parent.version(parent.interface_signature(),make_session,TAG,('special_loot/latest.py','special_loot/session.py','special_loot/smoke.py'))
