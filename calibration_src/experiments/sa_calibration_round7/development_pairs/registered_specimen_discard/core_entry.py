from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..joint_death_cases import candidate
from ..registered_boss_threshold import core_entry as parent
from . import session

TAG='+physical-split-survivor-dagger-discard-v1'
FILES=tuple('development_pairs/registered_specimen_discard/'+s for s in ('core_entry.py','session.py','panache_entry.py'))+(
    'development_pairs/registered_boss_threshold/session.py','combat_rewards/split_boss.py','death_family/session.py',
    'combat_edges/last_stops/choices/session.py','bonfire_colorless/mixed_hand/selection.py',
    'development_pairs/fixed_hand_bottles/session.py','development_pairs/fixed_hand_bottles/queue.cpp')
wrap=_local_dependencies(candidate.wrap,session=session,TAG=TAG,SOURCES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
