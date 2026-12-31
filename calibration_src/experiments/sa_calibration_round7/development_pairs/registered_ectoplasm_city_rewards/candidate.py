from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_ectoplasm_next_fight import candidate as previous
from . import session

parent = previous.parent
FILES = ('development_pairs/registered_ectoplasm_next_fight/session.py',
         'development_pairs/registered_ectoplasm_city_rewards/candidate.py',
         'development_pairs/registered_ectoplasm_city_rewards/session.py')
wrap = bind(builder.wrap, session=session, TAG='+city-ectoplasm-purse-bowl-v1', FILES=FILES)
runtime = wrap(parent)
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
