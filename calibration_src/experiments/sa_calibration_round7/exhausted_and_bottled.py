"""Keep the exhausted fungal turn and Bottled Lightning's simultaneous inventory controls."""
from dataclasses import replace
from . import city_and_endgame as parent
from .fungal_end import session as fungus
from .lightning_belt import session as lightning
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG="+r7-exhausted-and-bottled-v53"


def make_engine(*,neow_curse_timing="settled"):
    return lightning.install(parent.make_engine(neow_curse_timing=neow_curse_timing))


class Session(Projected):
    def project(self,frame):
        result=fungus.project(frame,self.engine)
        return replace(result,state=replace(result.state,state_version=result.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,("exhausted_and_bottled.py","fungal_end/session.py","lightning_belt/session.py"))
