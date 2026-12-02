from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_discovery_repairs import core_entry as parent
from . import session
TAG='+campfire-upgrade-power-potion-v1'
FILES=tuple('development_pairs/registered_heart_grid_belt/'+n for n in ('core_entry.py','session.py','panache_entry.py'))+(
    'deep_state/smith_fear/session.py',)
wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_session=core.make_session
make_engine=core.make_engine
interface_signature=core.interface_signature
checks=core.checks
