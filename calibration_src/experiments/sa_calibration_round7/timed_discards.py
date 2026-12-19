"""Original potion targets and discard selection on the full physical interface."""
from . import timed_split
from .bonfire_colorless.mixed_hand.candidate import wrap

edition=wrap(timed_split,timed_split.checks)
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
