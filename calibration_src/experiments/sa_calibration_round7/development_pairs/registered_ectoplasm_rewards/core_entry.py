from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_boss_relic_offers import core_entry as parent
from . import session
TAG='+act-two-bell-ectoplasm-energy-bowl-v1'
FILES=tuple('development_pairs/registered_ectoplasm_rewards/'+n for n in ('session.py','core_entry.py','panache_entry.py'))+(
    'development_pairs/bowl_doll_followups/session.py','development_rewards/encounters/session.py','special_loot/session.py','combat_rewards/session.py')
wrap=bind(parent.wrap,session=session,TAG=TAG,FILES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
