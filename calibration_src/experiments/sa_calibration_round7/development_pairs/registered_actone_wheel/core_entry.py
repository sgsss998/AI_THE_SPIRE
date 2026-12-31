from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_wheel_removal import core_entry as previous
from ..registered_paid_removals import core_entry as paid
from . import session
TAG='+act-one-original-wheel-purge-v1'
FILES=tuple('development_pairs/registered_actone_wheel/'+k for k in ('core_entry.py','session.py','panache_entry.py'))+previous.FILES
wrap=bind(previous.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(previous.wrap(paid))
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
