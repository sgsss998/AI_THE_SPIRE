from ... import settled_process_branches as baseline
from ...late_shops.courier.training.candidate import wrap as courier
from .candidate import wrap
parent=baseline.parent
inner=wrap(baseline.inner)
edition=courier(inner,inner.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
courier_parent_signature=edition.courier_parent_signature
courier_extra=edition.courier_extra
checks=edition.checks
