"""Put the new physical room rules below the inventory and animation projections."""
from ..registered_shop_combat_pickers import edition as previous
from ..registered_dagger_roster import integration
from ..registered_rewards_and_guardian.composition import compose
from ..registered_corpse_hand_selection.candidate import wrap as discard
from ..registered_boss_bell_gifts.candidate import wrap as bell
from ..registered_sozu_house.candidate import wrap as house
from ..registered_shovel_campfire.candidate import wrap as shovel

parent_geometry = previous.parent_geometry
cut = previous.rules.index(previous.picker.wrap)
rules = previous.rules[:cut] + (discard, bell, house, shovel) + previous.rules[cut:]
runtime, geometry, SilentA20 = compose(parent_geometry, rules)
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
