from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_secret_fungus_turn import candidate as base
from ..registered_rewards_and_guardian.composition import compose
from . import session
FILES=('development_pairs/registered_spent_fungus_inputs/session.py','development_pairs/registered_spent_fungus_inputs/candidate.py',
       'development_pairs/registered_secret_fungus_turn/session.py','development_pairs/registered_retired_turns/session.py')
wrap=bind(builder.wrap,session=session,TAG='+spent-fungus-after-certified-cards-v1',FILES=FILES)
runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
