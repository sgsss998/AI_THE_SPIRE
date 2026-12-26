"""An independently signed addition for claiming the Singing Bowl at the burning elite."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_dot81_three_fixes import edition as previous
from ..registered_rewards_and_guardian.composition import compose
from . import session

FILES = tuple('development_pairs/registered_burning_elite_bowl/' + n for n in ('candidate.py', 'session.py')) + (
    'development_pairs/discovery_mechanics/elite_bowl.py',)
wrap = bind(builder.wrap, session=session, TAG='+registered-astrolabe-elite-bowl-v1', FILES=FILES)
runtime, geometry, SilentA20 = compose(previous.baseline.parent_geometry, previous.rules + (wrap,))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
