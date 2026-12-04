"""Allow physical basic and colored cards with verified Bonfire removal and HP settlement."""
from dataclasses import replace
from . import city_claims as parent
from .decision_details import Session as ProjectedSession
from .grid_controls import bonfire
from .opening_inventory import version

TAG = "+r7-bonfire-offerings-v31"


def make_engine(*, neow_curse_timing="settled"):
    return bonfire.install(parent.make_engine(neow_curse_timing=neow_curse_timing))


class Session(ProjectedSession):
    def project(self, frame):
        return replace(frame, state=replace(frame.state, state_version=frame.state.state_version+TAG))

    def reset(self, *args, **kwargs):
        with self._lock:
            return self.project(self.delegate.reset(*args, **kwargs))

    def reset_fixture(self, *args, **kwargs):
        with self._lock:
            return self.project(self.delegate.reset_fixture(*args, **kwargs))

    def step(self, *args, **kwargs):
        with self._lock:
            return self.project(self.delegate.step(*args, **kwargs))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(parent.make_session(engine), engine)


def interface_signature():
    return version(parent.interface_signature(), make_session, TAG, (
        "bonfire_offerings.py", "grid_controls/bonfire.py",
    ))
