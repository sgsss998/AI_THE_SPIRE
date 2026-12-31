from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_rooms_and_boss_gifts import edition as parent
from . import session
FILES=tuple('development_pairs/registered_ectoplasm_guardian_bowl/'+name for name in ('candidate.py','session.py'))
wrap=bind(builder.wrap,session=session,TAG='+guardian-ectoplasm-bowl-v1',FILES=FILES)
runtime=wrap(parent)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
