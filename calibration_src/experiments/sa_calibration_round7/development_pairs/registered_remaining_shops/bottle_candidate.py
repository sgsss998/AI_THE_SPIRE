from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry
from . import bottle

FILES=('development_pairs/registered_remaining_shops/bottle.py',
       'development_pairs/registered_remaining_shops/bottle_candidate.py','shop_extra/session.py')
wrap=bind(core_entry.wrap,session=bottle,TAG='+mandatory-merchant-bottled-skill-v1',FILES=FILES)
