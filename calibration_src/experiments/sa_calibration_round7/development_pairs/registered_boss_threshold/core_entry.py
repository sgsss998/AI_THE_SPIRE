from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..joint_death_cases import candidate
from ..registered_encounters import core_entry as parent
from . import session

TAG='+physical-slime-boss-preparing-poison-and-clean-specimen-v1'
FILES=tuple('development_pairs/registered_boss_threshold/'+s for s in ('core_entry.py','session.py','observer.py','position.cpp'))+('combat_rewards/split_boss.py','development_pairs/joint_death_cases/candidate.py')
wrap=_local_dependencies(candidate.wrap,session=session,TAG=TAG,SOURCES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
