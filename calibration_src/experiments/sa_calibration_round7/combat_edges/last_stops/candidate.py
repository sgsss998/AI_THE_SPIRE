"""Compose the residual death controls with the release that replays both Act I bosses."""
from dataclasses import replace
from ... import first_act_bosses as base
from ...opening_inventory import version
from .session import attach

make_engine=base.make_engine
TAG="+ordinary-death-receipts-v1"
class Session(base.Session):
    @staticmethod
    def stamp(f):
        f=base.Session.stamp(f)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(attach(base.assemble(e)),e)

def interface_signature():
    return version(base.interface_signature(),make_session,TAG,("combat_edges/last_stops/session.py","combat_edges/last_stops/candidate.py"))
