from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_bowl_following import core_entry as parent
from . import session
TAG='+act-two-split-thief-purse-crown-bowl-v1'
FILES=tuple('development_pairs/registered_tenth_rewards/'+n for n in ('core_entry.py','session.py','panache_entry.py'))+(
    'death_family/thief_rewards/session.py','reward_family/returned_gold.py','development_pairs/registered_looter_bowl/session.py','linked_loot/purse.py')
wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
