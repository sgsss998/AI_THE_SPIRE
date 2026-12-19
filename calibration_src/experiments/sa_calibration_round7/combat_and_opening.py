"""Expose independently bound post-death combat inputs and Neow's potion inventory."""
from . import bonfire_offerings as parent
from .ordinary_followup.session import attach
from .reward_options import neow, projection
from .opening_inventory import version
from dataclasses import replace

TAG = "+r7-combat-and-opening-v32"
make_engine = parent.make_engine


class Session(parent.Session):
    def project(self, frame):
        observed = projection.project(frame,self.engine)
        return replace(observed,state=replace(observed.state,state_version=observed.state.state_version+TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    owner = parent.make_session(engine)
    neow.install(owner)
    return Session(attach(owner),engine)


def interface_signature():
    return version(parent.interface_signature(), make_session, TAG, (
        "combat_and_opening.py","ordinary_followup/session.py","reward_options/neow.py","reward_options/projection.py",
    ))
