"""Layer observed Liquid Memories returns over the common 367-game baseline."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_unified_candidate import core_entry as parent
from . import session

TAG='+liquid-previous-casualty-return-v1'
FILES=tuple('development_pairs/registered_liquid_return_family/'+n for n in
            ('core_entry.py','session.py','panache_entry.py'))
wrap=bind(builder.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
