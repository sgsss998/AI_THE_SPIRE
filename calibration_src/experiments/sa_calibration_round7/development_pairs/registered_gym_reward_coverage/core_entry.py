from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_choice_and_queue import core_entry as parent
from . import session
TAG='+four-card-reward-entropic-brew-v1'
FILES=('development_pairs/registered_gym_reward_coverage/core_entry.py','development_pairs/registered_gym_reward_coverage/session.py',
       'reward_family/card_bundles.py','shop_range/followup/effects.py','reward_family/ordinary_belt.py')
wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
