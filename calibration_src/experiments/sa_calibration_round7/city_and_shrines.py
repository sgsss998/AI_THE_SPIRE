"""Preserve the Collector's true target slots and settle Neow, resurrection, and treasure."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import hidden_enemy_moves as previous, combat_targets_and_loot as targets
from .advanced_choices import neow
from .deep_state.collector import with_torches
from .opening_inventory import version
from .treasure_claims import session as chest
from .v32_settlement.session import SettlementMixin

TAG = "+r7-city-and-shrines-v36"


class Setup(SettlementMixin,targets.Setup):
    pass


class Engine(targets.Engine):
    setup_class=Setup


native_build=_local_dependencies(targets.parent.city_claims.make_engine,
                                build=_local_dependencies(targets.parent.city_claims.build,Engine=Engine))
make_engine=_local_dependencies(targets.parent.make_engine,build=native_build)
assemble_targets=_local_dependencies(targets.make_session,companion_build=with_torches)


class Session(targets.parent.bonfire_offerings.Session):
    def project(self,frame):
        current=neow.project(chest.project(frame,self.engine),self.engine)
        return replace(current,state=replace(current.state,state_version=current.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(previous.Session(assemble_targets(engine),engine),engine)


def interface_signature():
    return version(previous.interface_signature(),make_session,TAG,(
        "city_and_shrines.py","advanced_choices/neow.py","v32_settlement/session.py","v32_settlement/ORIGINAL.json",
        "deep_state/collector/candidate.py","deep_state/collector/session.py","deep_state/collector/torch.py",
        "deep_state/collector/with_torches.py",
    ))
