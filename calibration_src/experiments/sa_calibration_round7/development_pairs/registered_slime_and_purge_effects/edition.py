"""Combine original-confirmed event, combat and merchant corrections at the public training entry point."""
from ..registered_courier_and_combat_rewards import edition as previous
from ..registered_rewards_and_guardian.composition import compose
from ..registered_dagger_roster import integration
from ..registered_round20_effects.candidate import wrap as fungus
from ..registered_mushroom_fruit.candidate import wrap as fruit
from ..registered_round21_wake.candidate import wrap as wake
from ..registered_strawberry_bell.candidate import wrap as bell
from ..registered_cauldron_elite_bowl.candidate import wrap as bowl
from ..registered_arena_rewards.candidate import wrap as arena
from ..registered_ectoplasm_next_fight.candidate import wrap as chosen
from ..registered_ectoplasm_city_loot.candidate import wrap as parasite
from ..registered_nine_permanent_origins.forge_edition import wrap as forge
from ..registered_nine_permanent_origins.bonfire_edition import wrap as bonfire
from ..registered_remaining_shops.bottle_candidate import wrap as bottled_skill
from ..registered_remaining_shops.brew_phases import wrap as brew
from ..registered_split_slime_terminal.edition import wrap as terminal

parent_geometry=previous.parent_geometry
cut=previous.rules.index(previous.picker)
rules=(previous.rules[:cut]+(fungus,fruit,wake,bell,bowl,arena,chosen,parasite,forge,bonfire,bottled_skill)
       +previous.rules[cut:]+(brew,terminal))
runtime,geometry,SilentA20=compose(parent_geometry,rules)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
