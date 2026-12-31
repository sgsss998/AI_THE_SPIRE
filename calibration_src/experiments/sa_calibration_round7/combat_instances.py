"""Physical hand and enemy selections combined with boss rewards and transitions."""
from dataclasses import replace
from .boss_victory import transform as parent
from .combat_edges.last_stops.choices.session import CombatChoiceMixin, attach as attach_choices
from .combat_edges.last_stops.poison_split.descendants import NativeRows, attach as attach_descendants
from .deep_state.gremlin_leader.session import Session as GremlinTargets
from .linked_loot.bottle import install
from .linked_treasures import assemble
from .liquid_memories.single.session import SingleMemoryMixin
from .opening_inventory import version
from .transactions import configure

TAG = "+r7-combat-instances-v19"


class Engine(SingleMemoryMixin,CombatChoiceMixin,parent.Engine):
    pass


def make_engine(*,neow_curse_timing="settled"):
    return install(configure(Engine(neow_curse_timing=neow_curse_timing)))


class Session(parent.Session):
    def stamp(self,frame):
        frame = super().stamp(frame)
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    owner = attach_descendants(attach_choices(assemble(engine)))
    session = Session(NativeRows(owner,engine),engine)
    return GremlinTargets(session,engine)


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "combat_instances.py","combat_edges/last_stops/choices/session.py","combat_edges/last_stops/choices/physical.cpp",
        "combat_edges/last_stops/poison_split/descendants.py","liquid_memories/single/session.py",
        "liquid_memories/single/physical.cpp","deep_state/gremlin_leader/session.py",
    ))
