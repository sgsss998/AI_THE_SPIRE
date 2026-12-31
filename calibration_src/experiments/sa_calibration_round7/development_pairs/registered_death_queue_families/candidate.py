from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_chests_and_transforms import edition as base
from . import barrier
adapter=SimpleNamespace(install_engine=barrier.install,install=lambda owner:owner)
FILES=tuple('development_pairs/registered_death_queue_families/'+f for f in ('candidate.py','barrier.py','settle.cpp'))
wrap=bind(builder.wrap,session=adapter,TAG='+original-lethal-block-v1',FILES=FILES)
runtime=wrap(base);runtime.parent_edition=base
make_session,make_engine=runtime.make_session,runtime.make_engine
interface_signature,checks=runtime.interface_signature,runtime.checks
