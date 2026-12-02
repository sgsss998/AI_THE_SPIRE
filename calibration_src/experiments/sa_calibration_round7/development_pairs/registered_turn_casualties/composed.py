from ..registered_rooms_and_boss_gifts import edition as base
from ..registered_rewards_and_guardian.composition import compose
from ..registered_corpse_hand_selection.candidate import wrap as discard
from .candidate import wrap
cut=base.rules.index(discard)
runtime,geometry,SilentA20=compose(base.parent_geometry,base.rules[:cut]+(wrap,)+base.rules[cut:])
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
