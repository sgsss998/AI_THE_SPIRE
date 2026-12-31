"""Combine observed physical menu corrections before constructing the model vector."""
from ..registered_bell_hand_and_rewards import core_entry as baseline
from ..registered_ectoplasm_rewards import core_entry as ectoplasm
from ..registered_wheel_removal import core_entry as wheel
from ..registered_fruit_reward import core_entry as fruit

core = fruit.wrap(wheel.wrap(ectoplasm.wrap(baseline)))
TAG = fruit.TAG
make_engine = core.make_engine
make_session = core.make_session
interface_signature = core.interface_signature
checks = core.checks
