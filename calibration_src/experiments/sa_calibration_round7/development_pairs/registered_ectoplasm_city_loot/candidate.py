from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_dagger_roster.integration import geometry_for
from ..registered_ectoplasm_next_fight import candidate as previous
from . import session

parent = previous.runtime
parent.parent_edition = previous.parent
parent.geometry = geometry_for(parent, previous.parent.geometry)
FILES = tuple('development_pairs/registered_ectoplasm_city_loot/' + name for name in ('candidate.py', 'session.py'))
wrap = bind(builder.wrap, session=session, TAG='+shelled-ectoplasm-bowl-v1', FILES=FILES)
runtime = wrap(parent)
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
