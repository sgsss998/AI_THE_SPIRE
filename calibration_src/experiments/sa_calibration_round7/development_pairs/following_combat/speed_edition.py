from . import edition as base
from .speed_grid import wrap
from ...late_shops.courier.training.candidate import wrap as courier
inner=wrap(base.inner)
edition=courier(inner,inner.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
courier_parent_signature=edition.courier_parent_signature
courier_extra=edition.courier_extra
checks=edition.checks
