"""Compose retail-verified reward potion operation with a specific parent edition."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_joint_boundaries import edition as base
from . import session

FILES=('development_pairs/registered_reward_bottles/session.py','development_pairs/registered_reward_bottles/candidate.py',
       'reward_family/ordinary_belt.py','shop_range/followup/effects.py','shop_range/session.py',
       'advanced_choices/rewards.py','development_rewards/encounters/chests.py')
wrap=bind(builder.wrap,session=session,TAG='+verified-reward-bottle-use-v1',FILES=FILES)
runtime=wrap(base)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
