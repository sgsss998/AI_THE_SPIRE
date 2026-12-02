from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_family_candidate import edition as base
from . import session

FILES=tuple('development_pairs/registered_fungi_rewards/'+s for s in ('session.py','candidate.py'))+(
    'development_pairs/registered_bandit_mask_loot/ORIGINAL_HOOKS.json','development_rewards/extra/session.py',
    'development_pairs/mushroom_statue_loot/session.py','elite_claims/session.py','linked_loot/purse.py')
wrap=bind(builder.wrap,session=session,TAG='+fungi-original-rewards-v1',FILES=FILES)
runtime=wrap(base)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
