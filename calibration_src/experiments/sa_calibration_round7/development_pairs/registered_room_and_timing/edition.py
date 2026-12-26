"""Use the same signed game interface for Ranwid, single and double Liquid Memories, and Swift Potion."""
from types import SimpleNamespace
from ..registered_inventory_controls import edition as parent
from ..registered_dagger_roster import integration
from ..registered_random12_boundaries.candidate import wrap as ranwid
from ..registered_liquid_return_family.core_entry import wrap as liquid
from ..registered_hand_bottle_rules.bark.edition import wrap as bark
from ..registered_hand_bottle_rules.swift.edition import wrap as swift
from ..registered_liquid_flight.edition import wrap as flight

runtime=parent
parent_geometry=parent
layout=parent.geometry
SilentA20=parent.SilentA20
for rule in (ranwid,liquid,bark,swift,flight):
    current=rule(runtime)
    current.parent_edition=runtime
    layout=integration.geometry_for(current,layout)
    SilentA20=integration.gym_for(current,SilentA20)
    runtime=current
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks

def tail(version):
    if version!=interface_signature().action_version:
        raise ValueError('Unregistered room and card timing actions')
    return parent.geometry.tail(parent.interface_signature().action_version)

geometry=SimpleNamespace(**dict(vars(layout),tail=tail))
