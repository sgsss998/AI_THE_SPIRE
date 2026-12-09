"""Carryable potions on both the original hand-selection and card-offer surfaces."""
from . import timed_ending
from .bonfire_colorless.mixed_hand.candidate import wrap as hand
from .nested_offers.candidate import wrap as offers

edition = offers(hand(timed_ending,timed_ending.checks))
make_engine = edition.make_engine
make_session = edition.make_session
interface_signature = edition.interface_signature
checks = edition.checks
