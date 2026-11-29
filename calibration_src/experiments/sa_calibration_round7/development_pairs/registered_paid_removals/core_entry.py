from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_reward_and_descendants import core_entry as parent
from . import session
TAG='+paid-beggar-cleric-deck-positions-v1'
FILES=tuple('development_pairs/registered_paid_removals/'+n for n in ('session.py','core_entry.py','panache_entry.py'))+(
    'development_pairs/event_deck_selection/session.py',)
wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
