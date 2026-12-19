from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...joint_death_cases import candidate
from .. import core_entry as parent
from . import session
TAG='+physical-unpoisoned-specimen-child-split-v1'
FILES=('development_pairs/registered_specimen_discard/descendants/core_entry.py',
       'development_pairs/registered_specimen_discard/descendants/session.py','dome/descendants.py',
       'development_pairs/registered_specimen_discard/descendants/move.py','development_pairs/gremlin_second_summon/rng.cpp',
       'shop_range/followup/effects.py')
wrap=_local_dependencies(candidate.wrap,session=session,TAG=TAG,SOURCES=FILES)
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
