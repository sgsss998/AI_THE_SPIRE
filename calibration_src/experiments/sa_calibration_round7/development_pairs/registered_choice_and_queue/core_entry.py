"""Combine independently tested state, picker and pending-action fixes on the same physical game."""
from ..registered_shrine_upgrade import core_entry as shrine
from ..registered_louse_choke import core_entry as choke
from ..registered_setup_optional import core_entry as setup
from ..registered_held_potions import core_entry as potion

combat = setup.wrap(choke.wrap(shrine))
core = potion.wrap(combat)
TAG = potion.TAG
make_engine = core.make_engine
make_session = core.make_session
interface_signature = core.interface_signature
checks = core.checks
