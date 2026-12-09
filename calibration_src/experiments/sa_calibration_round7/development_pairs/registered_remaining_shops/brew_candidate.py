from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry
from . import brew

FILES=('development_pairs/registered_remaining_shops/brew.py','development_pairs/registered_remaining_shops/brew_candidate.py',
       'shop_range/followup/effects.py','shop_range/followup/session.py')
wrap=bind(core_entry.wrap,session=brew,TAG='+merchant-purge-entropic-brew-v1',FILES=FILES)
