from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_wheel_removal import core_entry as parent
from . import session
TAG='+settled-ordinary-reward-fruit-juice-v1'
FILES=tuple('development_pairs/registered_fruit_reward/'+n for n in ('session.py','core_entry.py','panache_entry.py'))+(
    'special_loot/session.py','ordinary_pairs/reward_inventory/session.py','shop_range/session.py')
wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
