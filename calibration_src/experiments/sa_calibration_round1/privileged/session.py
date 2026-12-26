"""Versioned current-frame simulator-only observation. Public action behavior comes from the owner."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json

from experiments.policy_event_integration.session import load_extension
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from .. import release as r1

HERE=Path(__file__).resolve().parent
BUILD=HERE/"build/BUILD.json"
PIN="930fb6b6935bf2c5ef9e7325cebd7660fa32d9a79be49ca5321e0e2dceb16233"
TAG="+privileged-draw-top-v1"


@lru_cache(maxsize=1)
def observer():
    return load_extension(BUILD,PIN)


def enrich(frame, engine, session):
    """Extend the exact current public frame, with the lock of the session that owns this engine."""
    with session._lock:
        if session._frame is not frame:
            raise StaleFrameError("Top-card observation requires this owner's current frame")
        layer=session
        while "delegate" in vars(layer):
            layer=layer.delegate
        if getattr(layer,"backing",None) is not engine:
            raise InterfaceMismatch("Top-card observer and policy session use different engine instances")
        if (len(frame.state.vector),len(frame.supported_actions))!=(3118,193):
            raise InterfaceMismatch("Top-card extension requires an S3118/A193 base frame")
        source=engine._source
        if source._current.engine_steps!=frame.engine_steps:
            raise StaleFrameError("Underlying observation and supplied policy step differ")
        suffix=tuple(observer().draw_top(source._env,frame.engine_steps,frame.done))
        if suffix[-1]==2 and not 1<suffix[0]<=len(source._backend.CARD_IDS):
            raise InterfaceMismatch("Top card is not in the bound backend registry")
        state=replace(frame.state,vector=frame.state.vector+suffix,state_version=frame.state.state_version+TAG)
        return replace(frame,state=state)


class PrivilegedSession:
    def __init__(self, engine, owner):
        self.engine=engine
        self.base=owner

    def reset(self,*args,**kwargs):
        with self.base._lock:
            return enrich(self.base.reset(*args,**kwargs), self.engine, self.base)

    def step(self,action,*,frame_id,action_version):
        with self.base._lock:
            frame=self.base.step(action,frame_id=frame_id,action_version=action_version)
            return enrich(frame,self.engine,self.base)

    def real_action_mask(self,*,frame_id):
        return self.base.real_action_mask(frame_id=frame_id)

    def route_columns(self,*,frame_id):
        return self.base.route_columns(frame_id=frame_id)


def make_engine():
    return r1.make_engine()


def make_session(backing=None,*,engine_factory=r1.make_engine,session_factory=r1.make_session):
    engine=engine_factory() if backing is None else backing
    return PrivilegedSession(engine,session_factory(engine))


def interface_signature():
    parent=r1.interface_signature()
    parent.assert_matches(json.loads((HERE.parent/"R1_INTERFACE.json").read_bytes()))
    observer()
    def combine(previous, paths):
        digest=sha256(previous.encode())
        for p in paths:
            digest.update(sha256(p.read_bytes()).digest())
        return digest.hexdigest()
    return replace(parent,observation_dimension=3121,state_version=parent.state_version+TAG,
                   state_sha256=combine(parent.state_sha256,[HERE/"schema.json"]),
                   state_decoder_sha256=combine(parent.state_decoder_sha256,[HERE/"session.py",HERE/"probe.cpp",BUILD]))
