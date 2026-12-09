"""Integrate original simultaneous intent display and queued moves at the end of the Sentry fight."""
from dataclasses import replace
from . import sources_and_offers as parent
from .sentry_terminal import session as sentries
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG="+r7-terminal-sentries-v51"
make_engine=parent.make_engine

class Session(Projected):
    def project(self,frame):
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(sentries.Session(parent.make_session(engine)),engine)

def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,("sentry_receipts.py","sentry_terminal/session.py"))
