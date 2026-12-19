"""Install Sentry poison settlement over the independently registered lethal Dash rule."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...registered_three_shapes import core_entry as builder
from .. import core_entry as parent
from . import session

TAG = '+sentry-predator-poison-v1'
FILES = tuple('development_pairs/registered_sentry_boundary/'+name for name in (
    'predator/session.py','predator/core_entry.py','predator/panache_entry.py','shared_cleanup.py','cleanup.cpp'))
wrap = bind(builder.wrap, session=session, TAG=TAG, FILES=FILES)
core = wrap(parent)
make_engine = core.make_engine
make_session = core.make_session
interface_signature = core.interface_signature
checks = core.checks
