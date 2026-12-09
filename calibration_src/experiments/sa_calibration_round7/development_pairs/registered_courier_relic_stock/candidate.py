"""Attach the original Courier sale to the active version of the public interface."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry
from . import session

FILES=tuple('development_pairs/registered_courier_relic_stock/'+name for name in (
    'candidate.py','session.py','purchase.cpp','rules.py'))
wrap=bind(core_entry.wrap,session=session,TAG='+registered-courier-relic-stock-v1',FILES=FILES)
