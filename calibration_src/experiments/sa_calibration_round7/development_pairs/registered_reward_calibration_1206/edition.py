"""Integrate original-game verified reward and combat changes for the December 6 review."""
from ..registered_wing_and_split import edition as baseline
from ..registered_rewards_and_guardian.composition import compose
from ..registered_acid_horn_weak.edition import wrap as acid_horn
from ..registered_louse_nightmare.candidate import wrap as nightmare
from ..registered_secret_fungus.candidate import wrap as secret_technique
from ..registered_secret_fungus_turn.candidate import wrap as fungus_turn
from ..registered_spent_fungus_inputs.candidate import wrap as fungus_cards
from ..registered_crown_bowl_claim.edition import wrap as normal_elite_bowl
from ..registered_burning_elite_bowl.candidate import wrap as burning_elite_bowl
from ..registered_double_retain_split.candidate import wrap as retain_double_split
from ..registered_blade_spore_menu.candidate import wrap as blade_spore_menu

parent_geometry = baseline.parent_geometry
integration = baseline.integration
rules = baseline.rules[:-1] + (
    secret_technique, fungus_turn, fungus_cards, baseline.rules[-1], acid_horn, nightmare,
    normal_elite_bowl, burning_elite_bowl, retain_double_split, blade_spore_menu,
)
runtime, geometry, SilentA20 = compose(parent_geometry, rules)
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
