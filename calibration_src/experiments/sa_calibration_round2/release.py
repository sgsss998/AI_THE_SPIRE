"""Versioned public and draw-top entrances to the same calibrated R2 game."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from experiments.sa_calibration_round1 import release as previous
from experiments.sa_calibration_round1.privileged import session as draw_top
from .boss import session as game
from .events.quotes import QuoteSession, observer

HERE = Path(__file__).resolve().parent
R1 = HERE.parent / "sa_calibration_round1"
ENGINE_SOURCES = ("frontiers/__init__.py", "frontiers/session.py", "boss/session.py")
QUOTE_SOURCES = ("events/quotes.py", "events/quote.cpp", "events/build.py", "events/build/BUILD.json")


def make_engine():
    return game.make_engine()


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return QuoteSession(engine, game.make_session(engine))


def make_privileged_session(engine=None):
    engine = make_engine() if engine is None else engine
    return draw_top.PrivilegedSession(engine, make_session(engine))


def _fingerprint(parent, names):
    components = [(name, sha256((HERE / name).read_bytes()).hexdigest()) for name in names]
    return sha256(json.dumps([parent, components], ensure_ascii=True).encode()).hexdigest()


def interface_signature():
    parent = previous.interface_signature()
    parent.assert_matches(json.loads((R1 / "R1_INTERFACE.json").read_bytes()))
    observer()
    frame = make_session().reset(1)
    parent.assert_model_dimensions(len(frame.state.vector), len(frame.supported_actions))
    sources = ("release.py",) + ENGINE_SOURCES + QUOTE_SOURCES
    return replace(parent, state_version=frame.state.state_version,
                   state_sha256=_fingerprint(parent.state_sha256, sources),
                   state_decoder_sha256=_fingerprint(parent.state_decoder_sha256, sources),
                   action_adapter_version=parent.action_adapter_version + "+round2-v1",
                   action_source_sha256=_fingerprint(parent.action_source_sha256, ("release.py",) + ENGINE_SOURCES))


def privileged_signature():
    old = draw_top.interface_signature()
    old.assert_matches(json.loads((R1 / "privileged/INTERFACE.json").read_bytes()))
    public = interface_signature()
    def with_draw_top(value, extension):
        return sha256(json.dumps([value, extension]).encode()).hexdigest()
    signature = replace(public, observation_dimension=old.observation_dimension,
                        state_version=public.state_version + draw_top.TAG,
                        state_sha256=with_draw_top(public.state_sha256, old.state_sha256),
                        state_decoder_sha256=with_draw_top(public.state_decoder_sha256, old.state_decoder_sha256))
    frame = make_privileged_session().reset(1)
    signature.assert_model_dimensions(len(frame.state.vector), len(frame.supported_actions))
    assert signature.state_version == frame.state.state_version
    return signature
