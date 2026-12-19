"""Append one independently verified, model-facing pre-combat energy entitlement."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from experiments.policy_event_integration.session import load_extension
from .. import release

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build/BUILD.json"
PIN = "68fa13b170aa461561da889c6ff19c749a83a5e14f47935717e41d27affea58f"
TAG = "+tea-pending-v1"


@lru_cache(maxsize=1)
def observer():
    return load_extension(BUILD, PIN)


class TeaSession:
    def __init__(self, engine):
        self.engine = engine
        self.delegate = release.make_privileged_session(engine)
        self._lock = self.delegate.base._lock

    def __getattr__(self, name):
        return getattr(self.delegate, name)

    def _publish(self, frame):
        bit = int(observer().pending(self.engine._source._env, frame.engine_steps))
        state = replace(frame.state, vector=frame.state.vector + (bit,), state_version=frame.state.state_version + TAG)
        return replace(frame, state=state)

    def reset(self, *args, **kwargs):
        with self._lock:
            return self._publish(self.delegate.reset(*args, **kwargs))

    def step(self, action, *, frame_id, action_version):
        with self._lock:
            frame = self.delegate.step(action, frame_id=frame_id, action_version=action_version)
            return self._publish(frame)


def make_engine():
    return release.make_engine()


def make_session(engine=None):
    return TeaSession(make_engine() if engine is None else engine)


def interface_signature():
    parent = release.privileged_signature()
    observer()
    def fingerprint(base):
        value = sha256(base.encode())
        for p in (Path(__file__), HERE / "pending.cpp", BUILD):
            value.update(sha256(p.read_bytes()).digest())
        return value.hexdigest()
    signature = replace(parent, observation_dimension=parent.observation_dimension + 1,
                        state_version=parent.state_version + TAG, state_sha256=fingerprint(parent.state_sha256),
                        state_decoder_sha256=fingerprint(parent.state_decoder_sha256))
    frame = make_session().reset(1)
    signature.assert_model_dimensions(len(frame.state.vector), len(frame.supported_actions))
    assert frame.state.state_version == signature.state_version and frame.state.vector[-1] == 0
    return signature
