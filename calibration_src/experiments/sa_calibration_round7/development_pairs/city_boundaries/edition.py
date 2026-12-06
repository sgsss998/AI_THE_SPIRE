from ... import process_room_and_chest as base
from ...late_shops.courier.training.candidate import wrap as courier
from .candidate import wrap
inner=wrap(base.potions)
edition=courier(inner,inner.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
courier_parent_signature=edition.courier_parent_signature
courier_extra=edition.courier_extra
checks=edition.checks
