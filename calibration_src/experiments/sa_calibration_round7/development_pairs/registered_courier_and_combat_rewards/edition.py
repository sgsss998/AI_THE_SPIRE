"""Compose paid Courier stock, elite loot, boss gifts and proven combat casualties."""
from ..registered_combat_and_merchant_gifts import edition as previous
from ..registered_dagger_roster import integration
from ..registered_rewards_and_guardian.composition import compose
from ..registered_casualty_continuity.candidate import wrap as discard
from ..registered_poison_turn.candidate import wrap as spiker
from ..registered_courier_relic_stock.candidate import wrap as merchant
from ..registered_courier_relic_stock.followup import wrap as second_sale
from ..registered_louse_dagger_turn.candidate import wrap as louse
from ..registered_retired_slime_siblings.candidate import wrap as split_siblings
from ..registered_split_boss_offer.edition import wrap as split_potion
from ..registered_battle_offer_belt.edition import wrap as offer_belt
from ..registered_bowl_elite_loot.candidate import wrap as bowl
from ..registered_mango_bell.candidate import wrap as bell
from ..registered_ectoplasm_guardian_bowl.candidate import wrap as guardian
from ..registered_bark_bandits.candidate import wrap as bandits
from ..registered_bottled_adventurer.candidate import wrap as adventurer
from ..registered_mindbloom_guardian.candidate import wrap as mindbloom
from ..registered_permanent_picker_belt.edition import wrap as picker

parent_geometry=previous.parent_geometry
cut=previous.rules.index(picker)
rules=(previous.rules[:cut]+(discard,spiker,louse,split_siblings,split_potion,merchant,second_sale,
        bowl,bell,guardian,bandits,adventurer,mindbloom)+previous.rules[cut:]+(offer_belt,))
runtime,geometry,SilentA20=compose(parent_geometry,rules)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
