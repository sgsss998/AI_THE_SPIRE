"""Fixed development reference with all six picker editions, seven monster positions, and timed escape."""
from ..residual_potions import candidate as sixth,audit as picker_audit
from ...double_split import candidate as seven
from . import candidate
parent=seven.wrap(sixth,picker_audit)
edition=candidate.wrap(parent,parent.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
