"""Attach the checked cursed-chest transition to a supplied registered game edition."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import core_entry as builder
from ..registered_family_candidate import edition as parent
from . import session

FILES=('development_pairs/registered_cursed_chests/session.py','development_pairs/registered_cursed_chests/candidate.py')
wrap=bind(builder.wrap,session=session,TAG='+settled-cursed-key-chests-v1',FILES=FILES)
runtime=wrap(parent)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
