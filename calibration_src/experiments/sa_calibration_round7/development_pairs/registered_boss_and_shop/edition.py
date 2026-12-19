"""Combine original shop purchases, first-act boss loot, and second-generation Slime Boss splits."""
from ..registered_rewards_and_guardian import edition as parent, composition
from ..registered_dagger_roster import integration
from ..registered_stone_boss_loot.candidate import wrap as stone
from ..registered_child_split_lifecycle.candidate import wrap as split
from ..registered_shop_frontiers.candidate import wrap as shop

parent_geometry=parent
runtime,geometry,SilentA20=composition.compose(parent,(stone,split,shop))
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
