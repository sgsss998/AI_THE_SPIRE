from ..casualty_and_endgame import core_entry as parent
from .chest_candidate import wrap
edition=wrap(parent)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
