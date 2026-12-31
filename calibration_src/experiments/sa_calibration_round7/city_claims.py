"""Resolve physical treasure, key and City combat choices with S3168."""
from dataclasses import replace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import elite_and_campfire as elite, orb_cards as parent
from .deep_state.bronze_boss import orb_death
from .deep_state.city_parties import session as parties
from .opening_inventory import version
from .reward_carry import session as carry, tornado, emerald

TAG = "+r7-city-claims-v30"


class Setup(emerald.EmeraldMixin, tornado.TornadoMixin, carry.CarryMixin, elite.Setup):
    pass


class Engine(elite.Engine):
    setup_class = Setup


build = _local_dependencies(elite.parent.parent.belt.make_engine, Engine=Engine)


def make_engine(*, neow_curse_timing="settled"):
    engine = build(neow_curse_timing=neow_curse_timing)
    elite.parent.parent.legacy.install(engine)
    elite.lightning.install(engine)
    return tornado.install(engine)


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    owner = orb_death.attach(parties.attach(elite.make_session(engine)))
    publish = owner._publish

    def project(frame):
        f = tornado.project(carry.project(publish(frame), engine), engine)
        owner._public = f
        return f

    owner._publish = project
    return Session(owner, engine)


class Session(parent.Session):
    def _project(self, frame):
        projected = super()._project(frame)
        state = projected.state
        return replace(projected, state=replace(state, state_version=state.state_version + TAG))


def interface_signature():
    return version(parent.interface_signature(), make_session, TAG, (
        "city_claims.py", "reward_carry/session.py", "reward_carry/tornado.py",
        "reward_carry/emerald.py", "deep_state/bronze_boss/orb_death.py",
        "deep_state/bronze_boss/returned.cpp", "deep_state/city_parties/session.py",
    ))
