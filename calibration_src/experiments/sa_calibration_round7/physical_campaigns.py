"""Combine verified event, smith, slain-monster and physical-target modules for mixed discovery."""
from . import timed_encounters
from .deep_state.reptomancer_seven.edition import wrap as daggers
from .bonfire_colorless.mixed_hand.candidate import wrap as hand
from .nested_offers.candidate import wrap as offers
from .deep_state.smith_fear.edition import wrap as smith
from .deep_events.augmenter.candidate import wrap as transform

roster=daggers(timed_encounters.timed)
physical=hand(roster,roster.checks)
edition=transform(smith(offers(physical,physical.checks)))
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
