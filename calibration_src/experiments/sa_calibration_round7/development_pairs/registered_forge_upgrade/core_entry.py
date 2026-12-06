from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_retail_convergence import core_entry as parent
from . import session

TAG = '+ordinary-forge-physical-upgrades-v1'
FILES = ('development_pairs/registered_forge_upgrade/session.py','development_pairs/registered_forge_upgrade/core_entry.py',
         'development_pairs/event_deck_selection/session.py','development_pairs/registered_forge_upgrade/panache_entry.py')
wrap = bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
core = wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
