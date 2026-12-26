"""Apply the original-tested encounter and physical combat rules before the wide projection."""
from ..registered_boss_threshold import core_entry as boss
from ..registered_encounters import core_entry as base
from ..registered_bandit_mask_loot import core_entry as bandits
from ..registered_match_effects import core_entry as match
from . import late_rules

core=late_rules.wrap(boss.wrap(match.wrap(bandits.wrap(base))))
TAG=late_rules.TAG
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
