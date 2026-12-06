from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_chests_and_transforms import edition as base
from . import session
FILES=tuple('development_pairs/registered_turn_casualties/'+k for k in ('candidate.py','session.py','causal.py'))+('development_pairs/registered_ordinary_lethal/causal.py','development_pairs/registered_ordinary_lethal/control.cpp')
wrap=bind(builder.wrap,session=session,TAG='+turn-poison-relic-v1',FILES=FILES)
runtime=wrap(base);runtime.parent_edition=base
make_session,make_engine=runtime.make_session,runtime.make_engine
interface_signature,checks=runtime.interface_signature,runtime.checks
