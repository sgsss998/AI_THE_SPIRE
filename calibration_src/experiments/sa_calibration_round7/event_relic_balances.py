"""Expose settled original event balances and Act III parasite reward receipts."""
from dataclasses import replace
from . import living_relics as parent
from .deep_state.implant_loot import session as implant
from .event_balances import session as events
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG="+r7-event-relic-balances-v48"


def make_engine(*,neow_curse_timing="settled"):
    return events.install(implant.install(parent.make_engine(neow_curse_timing=neow_curse_timing)))


class Session(Projected):
    def project(self,frame):
        frame=events.project(frame,self.engine)
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,("event_relic_balances.py","event_balances/session.py",
        "event_balances/order.py","deep_state/implant_loot/session.py"))
