"""Terminal-state production stack followed by original dagger coordinates, held cards and nested offers."""
from ... import timed_ending
from ..reptomancer_seven.edition import wrap as targets
from ...bonfire_colorless.mixed_hand.candidate import wrap as held
from ...nested_offers.candidate import wrap as offers
roster=targets(timed_ending)
held_roster=held(roster,roster.checks)
runtime=offers(held_roster,held_roster.checks)
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
