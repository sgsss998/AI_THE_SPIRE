"""Install the physical Guardian rule on a versioned training interface."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from . import session

FILES = tuple('development_pairs/registered_guardian_terminal/' + name for name in ('candidate.py', 'session.py', 'settle.cpp'))
wrap = bind(builder.wrap, session=session, TAG='+guardian-lethal-twin-slam-v1', FILES=FILES)
