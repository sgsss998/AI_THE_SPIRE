"""Compose the verified cross-turn monster rows and the four retail wheel decisions."""
from ..registered_book_and_event_transforms import edition as previous
from ..registered_dagger_roster import integration
from ..registered_rewards_and_guardian.composition import compose
from ..registered_retired_turns.candidate import wrap as retired_turn
from ..registered_wheel_damage_timing.candidate import wrap as wheel

parent_geometry=previous.parent_geometry
rules=previous.rules+(retired_turn,wheel)
runtime, geometry, SilentA20=compose(parent_geometry,rules)
make_engine, make_session=runtime.make_engine,runtime.make_session
interface_signature, checks=runtime.interface_signature,runtime.checks
