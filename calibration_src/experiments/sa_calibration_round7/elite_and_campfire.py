"""Expose verified elite-relic picks, campfire inventory, and the Automaton's physical target order."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import boxes_and_discovery as parent
from .elite_claims import session as elite, lightning, pickups
from .grid_controls.inventory import InventoryGridMixin
from .deep_state.bronze_boss.session import attach
from .opening_inventory import version

TAG="+r7-elite-and-campfire-v28"


class Setup(pickups.ExtraMixin,lightning.BottleMixin,parent.Setup):
    pass


class Engine(InventoryGridMixin,parent.Engine):
    setup_class=Setup


build=_local_dependencies(parent.parent.belt.make_engine,Engine=Engine)


def make_engine(*,neow_curse_timing="settled"):
    return lightning.install(parent.parent.legacy.install(build(neow_curse_timing=neow_curse_timing)))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    owner=attach(parent.make_session(engine),engine)
    publish=owner._publish

    def project(frame):
        f=lightning.project(elite.project(publish(frame),engine),engine)
        owner._public=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
        return owner._public

    owner._publish=project
    return owner


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "elite_and_campfire.py","elite_claims/session.py","elite_claims/lightning.py",
        "elite_claims/pickups.py","grid_controls/inventory.py","deep_state/bronze_boss/session.py",
    ))
