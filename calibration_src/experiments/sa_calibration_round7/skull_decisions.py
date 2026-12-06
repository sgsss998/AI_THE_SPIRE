"""Represent the original Knowing Skull entry, priced choices and paid exit."""
from . import writing_and_card_potions as previous
from .knowing_skull import session as skull
from .development_rewards.late_gaps import value_receipts
from .opening_inventory import version
from .bonfire_offerings import Session as Projected
from dataclasses import replace

TAG="+r7-skull-decisions-v45"


def make_engine(*,neow_curse_timing="settled"):
    return value_receipts.install(previous.make_engine(neow_curse_timing=neow_curse_timing))


class Session(Projected):
    def project(self,frame):
        frame=value_receipts.project(frame,self.engine)
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(skull.Session(previous.make_session(engine),engine),engine)


def interface_signature():
    return version(previous.interface_signature(),make_session,TAG,("skull_decisions.py","knowing_skull/session.py",
        "knowing_skull/prices.cpp","development_rewards/late_gaps/value_receipts.py","development_rewards/late_gaps/purse_finish.cpp"))
