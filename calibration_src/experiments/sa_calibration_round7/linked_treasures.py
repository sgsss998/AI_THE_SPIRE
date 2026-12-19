"""Complete verified linked chest choices and the two poison-triggered Slime Boss splits."""
from dataclasses import replace
from . import boss_passage as parent
from .combat_edges.last_stops.poison_split.session import attach
from .linked_loot import bottle
from .linked_loot.chests import ChestMixin
from .opening_inventory import version
from .transactions import configure

TAG = "+r7-linked-treasures-v17"


class Setup(ChestMixin, parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class = Setup


def make_engine(*, neow_curse_timing="settled"):
    return bottle.install(configure(Engine(neow_curse_timing=neow_curse_timing)))


class Session(parent.Session):
    def stamp(self, frame):
        frame = bottle.project(super().stamp(frame),self.engine)
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))


def assemble(engine):
    return attach(parent.parent.assemble(engine))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(assemble(engine),engine)


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "linked_treasures.py","linked_loot/chests.py","linked_loot/bottle.py",
        "combat_edges/last_stops/poison_split/session.py",
    ))
