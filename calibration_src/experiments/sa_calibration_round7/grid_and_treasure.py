"""Compare permanent-deck decisions to the original screens and support independent treasure claims."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import belt_and_hand as parent
from .deep_state.chosen_byrd.session import attach
from .grid_controls.campfire import CampfireMixin
from .grid_controls import legacy
from .opening_inventory import version
from .reward_family import belt_candidate as belt
from .treasure_claims import session as treasure

TAG="+r7-grid-and-treasure-v26"


class Setup(treasure.TreasureMixin,belt.Setup):
    pass


class Engine(CampfireMixin,belt.Engine):
    setup_class=Setup


assemble_engine=_local_dependencies(belt.make_engine,Engine=Engine)


def make_engine(*,neow_curse_timing="settled"):
    return legacy.install(assemble_engine(neow_curse_timing=neow_curse_timing))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    owner=attach(parent.make_session(engine))
    publish=owner._publish

    def project(frame):
        f=legacy.project(treasure.project(publish(frame),engine),engine)
        owner._public=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
        return owner._public

    owner._publish=project
    return owner


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "grid_and_treasure.py","grid_controls/legacy.py","grid_controls/campfire.py",
        "grid_controls/ORIGINAL.json","treasure_claims/session.py","deep_state/chosen_byrd/session.py",
    ))
