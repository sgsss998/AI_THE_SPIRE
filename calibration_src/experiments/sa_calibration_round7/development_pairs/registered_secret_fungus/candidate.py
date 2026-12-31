"""Signed candidate for a lethal Choked trigger at the end of an original Secret Technique grid."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_wing_and_split import edition as base
from ..registered_rewards_and_guardian.composition import compose
from . import session
FILES=tuple('development_pairs/registered_secret_fungus/'+n for n in ('candidate.py','session.py'))
wrap=bind(builder.wrap,session=session,TAG='+secret-technique-lethal-spore-pick-v1',FILES=FILES)
runtime,geometry,SilentA20=compose(base.parent_geometry,base.rules[:-1]+(wrap,base.rules[-1]))
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
