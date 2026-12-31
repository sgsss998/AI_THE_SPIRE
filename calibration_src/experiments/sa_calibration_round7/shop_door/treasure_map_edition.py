"""R7 entry that keeps the unopened treasure room available from the map."""

from ..development_pairs.registered_rewards_and_guardian.composition import compose
from . import map_return_edition as parent
from .unopened_chest_map import wrap

runtime, geometry, SilentA20 = compose(parent, (wrap,))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
