"""Compose the library and Big Fish corrections before projecting model-wide features."""
from ..registered_event_followups import core_entry as fish
from ..registered_library_effects import core_entry as library
from ..unified_physical_calibration import core_entry as parent

core=fish.wrap(library.wrap(parent))
TAG=fish.TAG
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
