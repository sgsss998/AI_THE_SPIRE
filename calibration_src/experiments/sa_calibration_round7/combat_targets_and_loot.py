"""Bind surviving physical targets, post-pickup rewards and permanent deck selections."""
from dataclasses import replace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import books_and_gifts as parent
from .after_pickup import session as pickup
from .after_pickup.grids.session import CarriedGridMixin
from .deep_state.city_parties import companion_build
from .dome import session as dome
from .ordinary_followup import powers, removal
from .opening_inventory import version

TAG = "+r7-combat-targets-and-loot-v34"


class Setup(pickup.PickupMixin, parent.Setup):
    pass


class Engine(CarriedGridMixin, parent.Engine):
    setup_class = Setup


build = _local_dependencies(parent.city_claims.make_engine,
                            build=_local_dependencies(parent.city_claims.build, Engine=Engine))
make_engine = _local_dependencies(parent.make_engine, build=build)


class Session(parent.bonfire_offerings.Session):
    def project(self, frame):
        observed = removal.project(pickup.project(frame, self.engine), self.engine)
        return replace(observed, state=replace(observed.state, state_version=observed.state.state_version+TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    owner = companion_build.make_session(engine)
    return Session(powers.attach(dome.attach(owner)), engine)


def interface_signature():
    return version(parent.interface_signature(), make_session, TAG, (
        "combat_targets_and_loot.py", "after_pickup/session.py", "after_pickup/grids/session.py",
        "deep_state/city_parties/companion_build.py", "deep_state/city_parties/expanded.py",
        "deep_state/city_parties/companions.py", "dome/session.py", "dome/moves.cpp",
        "ordinary_followup/powers.py", "ordinary_followup/removal.py",
    ))
