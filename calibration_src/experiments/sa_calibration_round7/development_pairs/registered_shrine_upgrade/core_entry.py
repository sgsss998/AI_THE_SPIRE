from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_discovery_repairs import core_entry as parent
from . import session
TAG='+shrine-upgrade-with-liquid-memories-v1'
FILES=('development_pairs/registered_shrine_upgrade/session.py','development_pairs/registered_shrine_upgrade/core_entry.py',
       'development_pairs/registered_shrine_upgrade/panache_entry.py','development_pairs/event_deck_selection/session.py')
wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_session=core.make_session
make_engine=core.make_engine
checks=core.checks
interface_signature=core.interface_signature
