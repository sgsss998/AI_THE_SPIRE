from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..joint_discovery_replay import core_entry as parent
from . import session
TAG='+wrapped-hand-potion-queue-origin-v1'
FILES=tuple('development_pairs/registered_held_potions/'+k for k in ('core_entry.py','session.py','queue.cpp','panache_entry.py'))+(
    'selection_inventory/card_potions/cards.cpp','selection_inventory/remaining_belt/effects.cpp')
wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
