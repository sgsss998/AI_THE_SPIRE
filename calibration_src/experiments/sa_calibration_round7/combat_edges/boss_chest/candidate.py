"""Combine the reviewed chest with the frozen v8 interface and death-boundary checks."""
from dataclasses import replace
from experiments.sa_calibration_round7 import opening_inventory as parent
from ..residual.session import attach
from .session import LinkedKunaiMixin, project

TAG = "+tea-kunai-linked-chest"


class Setup(LinkedKunaiMixin, parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class = Setup


def make_engine(**kwargs):
    return parent.parent.configure(Engine(**kwargs))


class Session(parent.Session):
    def _publish(self, frame):
        f = project(self.engine, super()._publish(frame))
        self._latest = replace(
            f, state=replace(f.state, state_version=f.state.state_version + TAG)
        )
        return self._latest


def make_session(engine=None):
    e = make_engine() if engine is None else engine
    return Session(attach(parent.make_session(e)), e)


def interface_signature():
    return parent.version(
        parent.interface_signature(),
        make_session,
        TAG,
        (
            "combat_edges/residual/session.py",
            "combat_edges/boss_chest/session.py",
            "combat_edges/boss_chest/candidate.py",
        ),
    )
