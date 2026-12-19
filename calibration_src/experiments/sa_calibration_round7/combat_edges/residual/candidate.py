"""Candidate layered on the independently frozen split-slime adapter."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from .. import candidate as parent
from .session import attach

make_engine = parent.make_engine
TAG = "+fungal-mixed-and-potion-offers-v1"


class Session(parent.Session):
    def _publish(self, f):
        return replace(
            f, state=replace(f.state, state_version=f.state.state_version + TAG)
        )


def make_session(engine=None):
    return Session(attach(parent.make_session(engine)))


def interface_signature():
    old = parent.interface_signature()
    rule = Path(__file__).with_name("session.py").read_bytes()

    def derive(x):
        return sha256(x.encode() + rule).hexdigest()

    return replace(
        old,
        state_version=old.state_version + TAG,
        state_sha256=derive(old.state_sha256),
        state_decoder_sha256=derive(old.state_decoder_sha256),
        action_source_sha256=derive(old.action_source_sha256),
        action_adapter_version=old.action_adapter_version + TAG,
    )
