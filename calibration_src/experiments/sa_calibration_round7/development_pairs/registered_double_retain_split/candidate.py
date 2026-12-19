from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_dot81_three_fixes import edition as base
from ..registered_rewards_and_guardian.composition import compose
from . import session
TAG='+retained-empty-double-slime-split-v1'
FILES=('development_pairs/registered_double_retain_split/session.py','development_pairs/registered_double_retain_split/candidate.py')
wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
