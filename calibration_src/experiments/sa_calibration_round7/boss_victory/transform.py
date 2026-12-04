"""Boss chest physical transformations on the signed chest and Slime Boss edition."""
from dataclasses import replace
from .. import linked_treasures as parent
from .astrolabe import BossAstrolabeMixin

TAG = "+r7-boss-astrolabe-v18"


class Engine(BossAstrolabeMixin,parent.Engine):
    pass


def make_engine(*,neow_curse_timing="settled"):
    return parent.bottle.install(parent.configure(Engine(neow_curse_timing=neow_curse_timing)))


class Session(parent.Session):
    def stamp(self,frame):
        frame = super().stamp(frame)
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(parent.assemble(engine),engine)


def interface_signature():
    return parent.version(parent.interface_signature(),make_session,TAG,("boss_victory/transform.py","boss_victory/astrolabe.py"))
