"""Versioned Bonfire action bindings on the v46 aggregate; install also accepts newer engines."""
from dataclasses import replace
from .. import targeted_hand_and_cage as parent
from ..bonfire_offerings import Session as Projection
from ..opening_inventory import version
from .session import install

TAG = '+bonfire-colorless-grid-v1'

def make_engine(*,neow_curse_timing='settled'):
    return install(parent.make_engine(neow_curse_timing=neow_curse_timing))

class Session(Projection):
    def project(self,frame):
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)

def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,tuple('bonfire_colorless/'+x for x in ('candidate.py','session.py','RETAIL_CARDS.json')))
