from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from . import cauldron
FILES=tuple('development_pairs/registered_shop_acquisitions/'+n for n in ('cauldron_candidate.py','cauldron.py','instant.py','gift_purchase.py','gift_process.cpp'))
wrap=bind(builder.wrap,session=cauldron,TAG='+registered-cauldron-rewards-v1',FILES=FILES)
