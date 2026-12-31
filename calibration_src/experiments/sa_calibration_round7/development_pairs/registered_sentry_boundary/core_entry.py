"""Enable the original decision after a lethal Sentry Dash and a verified Horn draw."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_unified_candidate import core_entry as parent
from . import session

TAG = '+sentry-dash-horn-v1'
FILES = tuple('development_pairs/registered_sentry_boundary/'+name for name in
              ('session.py','core_entry.py','panache_entry.py','ShapesRoom.java','original.py'))
wrap = bind(builder.wrap, session=session, TAG=TAG, FILES=FILES)
core = wrap(parent)
make_engine = core.make_engine
make_session = core.make_session
interface_signature = core.interface_signature
checks = core.checks
