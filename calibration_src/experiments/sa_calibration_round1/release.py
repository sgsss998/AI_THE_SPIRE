"""Explicit R1 entry, sharing the frozen simulator with the original S3118 evaluator."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import json

from silent_env import silent_a20
from silent_env.interface import InterfaceMismatch
from .actions.chest_candidate import CandidateSession, FlexEngine

HERE = Path(__file__).resolve().parent


def make_engine():
    return FlexEngine()


def make_session(backing=None):
    """Each caller owns an engine. Attaching twice to a live game is unsupported."""
    engine = make_engine() if backing is None else backing
    if type(engine) is not FlexEngine:
        raise InterfaceMismatch("The calibrated session requires the R1 chest action backend")
    return CandidateSession(silent_a20._base_session(engine))


def interface_signature():
    parent = silent_a20.interface_signature()
    parent.assert_matches(json.loads((HERE / "BASELINE.json").read_bytes())["interface"])
    files = (Path(__file__), HERE / "actions/chest_candidate.py")
    sources = {p.relative_to(HERE).as_posix():sha256(p.read_bytes()).hexdigest() for p in files}
    digest = sha256(json.dumps([parent.action_source_sha256,sources],sort_keys=True).encode()).hexdigest()
    session = make_session()
    frame = session.reset(1)
    parent.assert_model_dimensions(len(frame.state.vector),len(frame.supported_actions))
    return replace(parent,state_version=frame.state.state_version,action_source_sha256=digest,
                   action_adapter_version=parent.action_adapter_version + "+round1-flex-chest-v1")
