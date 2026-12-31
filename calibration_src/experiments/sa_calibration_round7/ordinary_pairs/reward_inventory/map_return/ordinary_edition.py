"""Training entry for the original ordinary reward and map return checks."""

from ....development_pairs.registered_chosen_horn_1207 import edition as parent
from ....development_pairs.registered_rewards_and_guardian.composition import compose
from .ordinary_reward import wrap

runtime, geometry, SilentA20 = compose(parent, (wrap,))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
