"""Combine the three independently tested action restorations."""
from ..registered_wing_and_split import edition as baseline
from ..registered_rewards_and_guardian.composition import compose
from ..registered_acid_horn_weak.edition import wrap as acid_horn
from ..registered_louse_nightmare.candidate import wrap as nightmare
from ..registered_secret_fungus.candidate import wrap as secret_technique

rules = baseline.rules[:-1] + (secret_technique, baseline.rules[-1], acid_horn, nightmare)
runtime, geometry, SilentA20 = compose(baseline.parent_geometry, rules)
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
