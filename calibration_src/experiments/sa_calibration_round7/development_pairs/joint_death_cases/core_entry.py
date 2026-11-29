from ..casualty_and_endgame import core_entry as parent
from .candidate import wrap
release=wrap(parent)
make_engine=release.make_engine
make_session=release.make_session
checks=release.checks
interface_signature=release.interface_signature
