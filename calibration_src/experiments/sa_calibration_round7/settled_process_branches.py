"""R7 development interface with physical combat, held potion grants and the recorded Courier process suffix."""
from . import physical_branches
from .ordinary_pairs.brew import candidate as brew
from .late_shops.courier.training import candidate as courier

parent=physical_branches
inner=brew.wrap(parent)
edition=courier.wrap(inner,inner.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
courier_parent_signature=edition.courier_parent_signature
courier_extra=edition.courier_extra
checks=edition.checks
