"""Training entry for ordinary reward and visited shop map returns."""

from ..development_pairs.registered_rewards_and_guardian.composition import compose
from ..development_pairs.registered_wheel_curse_1207 import edition as parent
from .map_return import wrap

runtime, geometry, SilentA20 = compose(parent, (wrap,))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
