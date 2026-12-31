"""Silent A20 release combining signed shop, Library, event-copy and transformation rules."""
from ..registered_permanent_choices_and_shops import edition as previous
from ..registered_dagger_roster import integration
from ..registered_rewards_and_guardian.composition import compose
from ..registered_nine_permanent_origins.augment_edition import wrap as augmenter
from ..registered_nine_permanent_origins.duplicate_edition import wrap as duplicate
from ..registered_city_library_choices.candidate import wrap as library
from ..registered_permanent_picker_belt.edition import wrap as belt

parent_geometry = previous.parent_geometry
cut = previous.rules.index(belt)
rules = previous.rules[:cut] + (augmenter, duplicate, library) + previous.rules[cut:]
runtime, geometry, SilentA20 = compose(parent_geometry, rules)
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
