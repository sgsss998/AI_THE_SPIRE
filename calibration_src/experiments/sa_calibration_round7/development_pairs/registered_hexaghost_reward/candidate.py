"""Composable Hexaghost reward rule; leave each previously published edition untouched."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_unified_candidate import edition as base
from . import session

FILES = ('development_pairs/registered_hexaghost_reward/session.py',
         'development_pairs/registered_hexaghost_reward/candidate.py',
         'development_rewards/encounters/session.py', 'advanced_choices/rewards.py')
wrap = bind(builder.wrap, session=session, TAG='+verified-courier-hexaghost-reward-v1', FILES=FILES)
candidate = wrap(base)
make_session, make_engine = candidate.make_session, candidate.make_engine
interface_signature, checks = candidate.interface_signature, candidate.checks
