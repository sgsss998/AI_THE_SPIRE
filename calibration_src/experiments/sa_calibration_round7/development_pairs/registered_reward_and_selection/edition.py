"""Apply the camp rewards and choice rules before the two independent animation observers."""
from types import SimpleNamespace
from ..registered_inventory_controls import edition as parent
from ..registered_dagger_roster import integration
from ..registered_random12_boundaries.candidate import wrap as ranwid
from ..registered_liquid_return_family.core_entry import wrap as liquid
from ..registered_hand_bottle_rules.bark.edition import wrap as bark
from ..registered_hand_bottle_rules.swift.edition import wrap as swift
from ..registered_hand_bottle_rules.offer_brew.edition import wrap as brew
from ..registered_cursed_chests.candidate import wrap as chest
from ..registered_permanent_transforms.candidate import wrap as transform
from ..registered_fungi_rewards.candidate import wrap as mushrooms
from ..registered_elite_generation.candidate import wrap as black_star
from ..registered_single_elite_rewards.candidate import wrap as single_elite
from ..registered_death_lifecycle.candidate import wrap as horn
from ..registered_selection_controls.edition import wrap as selection
from ..registered_liquid_flight.edition import wrap as flight
from ..registered_selection_controls.exhaust import wrap as exhaust

# The flight observer checks its parent frame verbatim when inactive. The physical
# chest and card-choice layers must publish their own coordinates first.
parent_geometry=parent
runtime=parent
layout=parent.geometry
SilentA20=parent.SilentA20
for rule in (ranwid,liquid,bark,swift,brew,chest,transform,mushrooms,black_star,single_elite,horn,selection,flight,exhaust):
    layer=rule(runtime)
    layer.parent_edition=runtime
    layout=integration.geometry_for(layer,layout)
    SilentA20=integration.gym_for(layer,SilentA20)
    runtime=layer
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks


def tail(version):
    if version!=interface_signature().action_version:
        raise ValueError('Unknown public action version')
    return parent.geometry.tail(parent.interface_signature().action_version)

geometry=SimpleNamespace(**dict(vars(layout),tail=tail))
