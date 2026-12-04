"""The registered combined reward and lethal Guardian rules on the public Gym."""
from ..registered_reward_and_selection import edition as parent
from ..registered_adventurer_rewards.candidate import wrap as adventurer
from ..registered_bowl_enemy_rewards.candidate import wrap as bowl
from ..registered_guardian_terminal.candidate import wrap as guardian
from .composition import compose

parent_geometry = parent
runtime, geometry, SilentA20 = compose(parent, (adventurer, bowl, guardian))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
