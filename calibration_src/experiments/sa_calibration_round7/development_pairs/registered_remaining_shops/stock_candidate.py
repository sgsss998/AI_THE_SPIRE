from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from . import stock
FILES=tuple('development_pairs/registered_remaining_shops/'+n for n in ('stock.py','stock_candidate.py','StoreFlame.cpp'))+('late_shops/remaining_goods/session.py','development_pairs/registered_shop_acquisitions/gift_purchase.py')
wrap=bind(builder.wrap,session=stock,TAG='+maw-bank-flower-and-bottled-flame-v1',FILES=FILES)
