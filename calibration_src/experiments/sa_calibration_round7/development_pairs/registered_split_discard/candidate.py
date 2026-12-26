from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_combat_and_merchant_gifts import edition as base
from ..registered_rewards_and_guardian.composition import compose
from . import session
FILES=tuple('development_pairs/registered_split_discard/'+n for n in ('candidate.py','session.py'))+(
    'development_pairs/registered_child_split_lifecycle/lineage.py','development_pairs/registered_louse_dagger_turn/session.py',
    'selection_inventory/belt.py','selection_inventory/belt.cpp')
wrap=bind(builder.wrap,session=session,TAG='+carry-retired-parents-through-discard-v1',FILES=FILES)
runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
