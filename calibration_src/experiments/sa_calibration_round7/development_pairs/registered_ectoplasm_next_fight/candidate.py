from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_combat_and_merchant_gifts import edition as original_parent
from ..registered_ectoplasm_guardian_bowl import candidate as gate
from ..registered_dagger_roster.integration import geometry_for
parent=gate.wrap(original_parent)
parent.parent_edition=original_parent
parent.geometry=geometry_for(parent,original_parent.geometry)
from . import session
FILES=tuple('development_pairs/registered_ectoplasm_next_fight/'+n for n in ('candidate.py','session.py'))
wrap=bind(builder.wrap,session=session,TAG='+chosen-ectoplasm-bowl-v1',FILES=FILES)
runtime=wrap(parent)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
