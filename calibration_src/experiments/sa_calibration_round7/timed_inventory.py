"""Apply the extended original action space to the replayable merchant and shrine edition."""
from . import shop_and_shrine as parent
from .double_split.candidate import wrap as targets
from .selection_inventory.smoke_clock.candidate import wrap as clock
from .oracles import living_relics as base_checks

seven = targets(parent,base_checks)
edition = clock(seven,seven.checks)
make_engine = edition.make_engine
make_session = edition.make_session
interface_signature = edition.interface_signature
checks = edition.checks
