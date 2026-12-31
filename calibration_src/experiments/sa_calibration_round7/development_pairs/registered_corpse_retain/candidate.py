from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_courier_and_combat_rewards import edition as base
from ..registered_rewards_and_guardian.composition import compose
from . import session
FILES=tuple('development_pairs/registered_corpse_retain/'+n for n in ('candidate.py','session.py'))+(
    'development_pairs/registered_retired_turns/session.py','development_pairs/registered_retired_turns/control.cpp')
wrap=bind(builder.wrap,session=session,TAG='+retain-before-crossing-retired-actors-v1',FILES=FILES)
runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
