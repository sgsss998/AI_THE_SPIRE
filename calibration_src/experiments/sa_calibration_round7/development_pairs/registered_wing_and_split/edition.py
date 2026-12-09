"""Expose the tested Golden Wing result, split-creature card selections and shared death clock."""
from ..registered_round25_fungus import edition as previous
from ..registered_split_retain.candidate import wrap as retain
from ..registered_split_skill_discard.candidate import wrap as discard
from ..registered_golden_wing_leave.candidate import wrap as wing
from ..registered_dagger_roster import integration
from ..registered_rewards_and_guardian.composition import compose

parent_geometry=previous.parent_geometry
rules=previous.rules[:-1]+(retain,discard,wing,previous.wrap)
runtime,geometry,SilentA20=compose(parent_geometry,rules)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
