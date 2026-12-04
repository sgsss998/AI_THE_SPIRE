"""Test independent fixes for the two first stops verified against the original game."""
from ..registered_wing_and_split import edition as baseline
from ..registered_rewards_and_guardian.composition import compose
from ..registered_acid_horn_followup.edition import wrap as acid_horn
from ..registered_louse_nightmare.candidate import wrap as nightmare

runtime, geometry, SilentA20 = compose(baseline, (acid_horn, nightmare))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
