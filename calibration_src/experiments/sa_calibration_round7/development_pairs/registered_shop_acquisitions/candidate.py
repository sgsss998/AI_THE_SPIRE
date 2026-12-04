from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from . import instant

FILES=tuple('development_pairs/registered_shop_acquisitions/'+n for n in ('candidate.py','instant.py','instant.cpp'))
wrap=bind(builder.wrap,session=instant,TAG='+original-shop-instant-relics-v1',FILES=FILES)
