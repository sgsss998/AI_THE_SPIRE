"""Expose room, potion, cursed chest and permanent transform rules through one Gym."""
from types import SimpleNamespace
from ..registered_room_and_timing import edition as parent
from ..registered_dagger_roster import integration
from ..registered_hand_bottle_rules.offer_brew.edition import wrap as brew
from ..registered_cursed_chests.candidate import wrap as chest
from ..registered_permanent_transforms.candidate import wrap as transform

runtime = parent
parent_geometry = parent
layout = parent.geometry
SilentA20 = parent.SilentA20
for rule in (brew, chest, transform):
    current = rule(runtime)
    current.parent_edition = runtime
    layout = integration.geometry_for(current, layout)
    SilentA20 = integration.gym_for(current, SilentA20)
    runtime = current

make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks


def tail(version):
    if version != interface_signature().action_version:
        raise ValueError('Unregistered action version')
    return parent.geometry.tail(parent.interface_signature().action_version)


geometry = SimpleNamespace(**dict(vars(layout), tail=tail))
