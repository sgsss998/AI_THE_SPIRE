from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_courier_and_combat_rewards import edition as base
from ..registered_rewards_and_guardian.composition import compose
from . import session
FILES=tuple('development_pairs/registered_split_retain/'+n for n in ('candidate.py','session.py'))+(
    'development_pairs/registered_split_discard/session.py','development_pairs/retail_combat/retained_split.py')
wrap=bind(builder.wrap,session=session,TAG='+split-optional-retention-v1',FILES=FILES)
runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
