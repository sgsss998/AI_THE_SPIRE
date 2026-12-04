from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_child_split_lifecycle import candidate as base
from ..registered_three_shapes import core_entry as builder
from . import session
FILES=tuple('development_pairs/registered_retired_slime_siblings/'+n for n in ('candidate.py','session.py'))
wrap=bind(builder.wrap,session=session,TAG='+slime-sibling-dead-split-v1',FILES=FILES)
runtime=wrap(base);runtime.parent_edition=base
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
