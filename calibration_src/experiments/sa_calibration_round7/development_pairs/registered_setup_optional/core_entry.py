from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..joint_death_cases import candidate
from ..registered_reward_and_descendants import core_entry as parent
from . import session
TAG='+settled-opponent-setup-and-liquid-card-choice-v1'
FILES=tuple('development_pairs/registered_setup_optional/'+s for s in ('core_entry.py','session.py','unload.py','panache_entry.py'))+(
    'development_pairs/mushroom_discard_picker/session.py','hand_edges/session.py','development_pairs/registered_enemy_exits/session.py','development_pairs/registered_enemy_exits/settle.cpp','liquid_memories/single/session.py')
wrap=bind(candidate.wrap,session=session,TAG=TAG,SOURCES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
