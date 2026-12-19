from ..registered_courier_and_combat_rewards import edition as base
from ..registered_rewards_and_guardian.composition import compose
from .candidate import wrap
runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
