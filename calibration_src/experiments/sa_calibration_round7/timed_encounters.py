"""Seven physical targets, timed escape, and both live card-selection families."""
from . import smoke_and_boss
from .double_split.candidate import wrap as targets
from .selection_inventory.smoke_clock.candidate import wrap as clock
from .bonfire_colorless.mixed_hand.candidate import wrap as hand
from .nested_offers.candidate import wrap as offers
from .oracles import living_relics as base_checks

seven=targets(smoke_and_boss,base_checks)
timed=clock(seven,seven.checks)
edition=offers(hand(timed,timed.checks))
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
