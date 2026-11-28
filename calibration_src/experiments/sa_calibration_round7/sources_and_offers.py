"""Keep separately observed event commands and settle original Act III darkling group rewards."""
from dataclasses import replace
from . import event_relic_balances as parent
from .bonfire_offerings import Session as Projected
from .deep_state.darkling_loot import session as darklings
from .event_offers import session as events
from .opening_inventory import version

TAG="+r7-sources-and-offers-v49"


def make_engine(*,neow_curse_timing="settled"):
    return darklings.install(parent.make_engine(neow_curse_timing=neow_curse_timing))


class Session(Projected):
    def project(self,frame):
        result=events.project(frame,self.engine)
        return replace(result,state=replace(result.state,state_version=result.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,("event_offers/session.py","sources_and_offers.py",
        "deep_state/darkling_loot/session.py"))
