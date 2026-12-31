"""Compose validated hand potions, Wheel rewards and Duplicator choices on the 96/367 edition."""
from types import SimpleNamespace
from ..registered_family_candidate import edition as parent,geometry as parent_geometry,gym_env
from ..registered_dagger_roster import integration
from ..registered_hand_bottle_rules.deferred.edition import wrap as deferred
from ..registered_hand_bottle_rules.advanced.edition import wrap as advanced
from ..registered_wheel_prize_items.candidate import wrap as wheel
from ..registered_duplicator.candidate import wrap as duplicate

runtime=parent
layout=parent_geometry
SilentA20=gym_env.SilentA20
for rule in (deferred,advanced,wheel,duplicate):
    layer=rule(runtime)
    layer.parent_edition=runtime
    layout=integration.geometry_for(layer,layout)
    SilentA20=integration.gym_for(layer,SilentA20)
    runtime=layer
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks

def tail(version):
    if version!=interface_signature().action_version:raise ValueError('Wrong inventory action coordinates')
    return parent_geometry.tail(parent.interface_signature().action_version)

geometry=SimpleNamespace(**dict(vars(layout),tail=tail))
