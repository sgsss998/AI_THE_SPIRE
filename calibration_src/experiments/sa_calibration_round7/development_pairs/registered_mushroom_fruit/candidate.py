from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_round20_effects import candidate as base
from ..registered_rewards_and_guardian.composition import compose
from . import session
FILES=tuple('development_pairs/registered_mushroom_fruit/'+n for n in ('candidate.py','session.py'))+(
    'combat_rewards/ambush.py','development_pairs/registered_dagger_roster/session.py')
wrap=bind(builder.wrap,session=session,TAG='+mushrooms-confirm-fruit-juice-v1',FILES=FILES)
runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
