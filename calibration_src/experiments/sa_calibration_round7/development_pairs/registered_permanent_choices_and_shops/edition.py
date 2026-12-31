"""Public Silent A20 edition with the physically verified store, city and permanent selections."""
from ..registered_slime_and_purge_effects import edition as previous
from ..registered_rewards_and_guardian.composition import compose
from ..registered_dagger_roster import integration
from ..registered_split_discard.candidate import wrap as split_discard
from ..registered_ectoplasm_city_rewards.candidate import wrap as city_rewards
from ..registered_remaining_shops.stock_candidate import wrap as merchant
from ..registered_nine_permanent_origins.astro_edition import wrap as astrolabe

parent_geometry = previous.parent_geometry
start = previous.rules.index(previous.chosen)
assert previous.rules[start:start + 2] == (previous.chosen, previous.parasite)
rules = previous.rules[:start] + (city_rewards,) + previous.rules[start + 2:]
cut = rules.index(previous.previous.picker)
rules = rules[:cut] + (split_discard, merchant, astrolabe) + rules[cut:]
runtime, geometry, SilentA20 = compose(parent_geometry, rules)
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
