"""Apply held relic rules to Big Fish and preserve physical choices in two City combat selectors."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import grid_and_treasure as parent
from .event_box.cursed_reward import DollMixin
from .deep_state.discovery_card.session import attach as attach_discovery
from .deep_state.fungal_parasite.setup_hand import attach as attach_setup
from .opening_inventory import version

TAG="+r7-boxes-and-discovery-v27"


class Setup(DollMixin,parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class=Setup


assemble_engine=_local_dependencies(parent.belt.make_engine,Engine=Engine)


def make_engine(*,neow_curse_timing="settled"):
    return parent.legacy.install(assemble_engine(neow_curse_timing=neow_curse_timing))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    owner=attach_discovery(attach_setup(parent.make_session(engine)))
    publish=owner._publish

    def project(frame):
        f=publish(frame)
        owner._public=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
        return owner._public

    owner._publish=project
    return owner


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "boxes_and_discovery.py","event_box/cursed_reward.py","event_box/HELD_RELICS.json",
        "deep_state/discovery_card/session.py","deep_state/fungal_parasite/setup_hand.py",
    ))
