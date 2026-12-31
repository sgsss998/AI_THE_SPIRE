from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from . import session

FILES = tuple('development_pairs/registered_shop_frontiers/'+n for n in ('candidate.py','session.py','prediction.py','process.cpp','POOL.json','HELD.json'))
wrap = bind(builder.wrap,session=session,TAG='+courier-colorless-original-settlement-v1',FILES=FILES)
