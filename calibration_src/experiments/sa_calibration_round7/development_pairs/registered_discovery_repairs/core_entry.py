"""Compose the independent menu and combat repairs before serializing the model state."""
from ..registered_forge_upgrade import core_entry as forge
from ..registered_paid_removals import core_entry as paid
from ..registered_actone_wheel import core_entry as wheel
from ..registered_enemy_exits import core_entry as louse
from ..registered_bonfire_city import core_entry as bonfire

events = wheel.wrap(paid.wrap(forge))
core = bonfire.wrap(louse.wrap(events))
TAG = bonfire.TAG
make_engine = core.make_engine
make_session = core.make_session
interface_signature = core.interface_signature
checks = core.checks
