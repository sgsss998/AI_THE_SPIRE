"""Tenth calibration candidate: physical sacrifices and optional removals at events."""
from dataclasses import replace

from . import gifts_and_combat as previous
from .opening_edges.shrine.session import ShrineRemovalMixin, bind_prize
from .opening_inventory import version
from .transactions import configure

TAG = "+r7-shrine-choices-v10"


class Engine(ShrineRemovalMixin, previous.Engine):
    pass


def make_engine(*, neow_curse_timing="settled"):
    return configure(Engine(neow_curse_timing=neow_curse_timing))


class Session(previous.Session):
    def _publish(self, frame):
        frame = super()._publish(frame)
        self._latest = replace(frame, state=replace(frame.state, state_version=frame.state.state_version + TAG))
        return self._latest


def assemble(engine, session_type):
    owner = previous.attach_split(previous.decisions.make_session(engine))
    owner = previous.attach_serpent(previous.attach_post_combat(owner))
    return bind_prize(session_type(owner, engine))


def make_session(engine=None):
    return assemble(make_engine() if engine is None else engine, Session)


def interface_signature():
    return version(previous.interface_signature(), make_session, TAG, (
        "shrine_choices.py", "opening_edges/shrine/session.py", "opening_edges/shrine/TIERS.json",
    ))
