"""V70 ordinary and recorded-process Courier purchases, with lossless optional original RNG state."""
from . import physical_cards_and_bronze as parent
from .late_shops.courier.training.candidate import wrap
edition=wrap(parent,parent.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
courier_parent_signature=edition.courier_parent_signature
courier_extra=edition.courier_extra
checks=edition.checks
