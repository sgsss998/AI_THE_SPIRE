from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_inventory_controls import edition as parent
from . import session
FILES=tuple('development_pairs/registered_bowl_enemy_rewards/'+n for n in ('candidate.py','session.py'))+('development_pairs/registered_looter_bowl/session.py','development_pairs/registered_elite_generation/session.py')
wrap=bind(builder.wrap,session=session,TAG='+ordinary-purses-bowl-v1',FILES=FILES)
runtime=wrap(parent)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
