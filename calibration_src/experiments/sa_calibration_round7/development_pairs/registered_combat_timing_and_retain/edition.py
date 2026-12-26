"""Public environment with registered elapsed time, ordered Sentry turns, bottle menus and retention."""
from ..registered_turns_and_wheel import edition as previous
from ..registered_dagger_roster import integration
from ..registered_rewards_and_guardian.composition import compose
from ..registered_corpse_retain.candidate import wrap as retain
from ..registered_round22_fungus.edition import wrap as fungus
from ..registered_round22_offer.edition import wrap as offer
from ..registered_round22_sentries.candidate import wrap as sentries

parent_geometry=previous.parent_geometry
rules=previous.rules+(retain,offer,sentries,fungus)
runtime,geometry,SilentA20=compose(parent_geometry,rules)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
