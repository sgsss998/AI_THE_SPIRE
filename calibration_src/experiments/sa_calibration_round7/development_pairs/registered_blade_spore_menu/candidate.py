"""Exact playable menu for a Blade Dance hand at a verified Fungi Beast death."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_dot81_three_fixes import edition as base
from ..registered_rewards_and_guardian.composition import compose
from . import session

FILES=tuple('development_pairs/registered_blade_spore_menu/'+n for n in ('session.py','candidate.py'))
wrap=bind(builder.wrap,session=session,TAG='+registered-strike-spore-blade-menu-v1',FILES=FILES)
runtime,geometry,SilentA20=compose(base.baseline.parent_geometry,base.rules+(wrap,))
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
