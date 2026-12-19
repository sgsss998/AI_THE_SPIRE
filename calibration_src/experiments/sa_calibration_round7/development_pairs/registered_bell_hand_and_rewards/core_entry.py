"""Run the physical card and reward rules on one registered Silent A20 environment."""
from ..registered_forethought_trigger import core_entry as hand
from ..registered_tenth_rewards import core_entry as thieves
from ..registered_boss_relic_offers import core_entry as bell

core = bell.wrap(thieves.wrap(hand))
TAG = bell.TAG
make_engine = core.make_engine
make_session = core.make_session
interface_signature = core.interface_signature
checks = core.checks
