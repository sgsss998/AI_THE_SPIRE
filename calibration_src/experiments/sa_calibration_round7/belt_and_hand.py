"""Add ordinary reward and event potion inputs and carry proven Curl Up receipts through Setup."""
from dataclasses import replace
from . import physical_draw_and_shop as parent
from .opening_inventory import version
from .deep_state.curled_setup.session import attach
from .reward_family import belt_candidate

TAG = "+r7-belt-and-hand-v25"
make_engine = belt_candidate.make_engine


def make_session(engine=None):
    owner = attach(belt_candidate.make_session(engine))
    publish = owner._publish

    def project(frame):
        public = publish(frame)
        owner._public = replace(public, state=replace(public.state, state_version=public.state.state_version+TAG))
        return owner._public

    owner._publish = project
    return owner


def interface_signature():
    return version(parent.interface_signature(), make_session, TAG, (
        "belt_and_hand.py", "event_leave/session.py", "deep_state/curled_setup/session.py",
        "reward_family/belt_candidate.py", "reward_family/ordinary_belt.py",
    ))
