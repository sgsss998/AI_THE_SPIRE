"""Combine event, merchant and elite rewards with single-owner combat settlement."""
from ..registered_rooms_and_boss_gifts import edition as previous
from ..registered_rewards_and_guardian.composition import compose
from ..registered_dagger_roster import integration
from ..registered_death_settlement_ownership.candidate import rules_for
from ..registered_corpse_hand_selection.candidate import wrap as hand
from ..registered_ordinary_lethal.candidate import wrap as lethal
from ..registered_turn_casualties.candidate import wrap as poison
from ..registered_spore_live_menu.candidate import wrap as spore
from ..registered_shop_acquisitions.cauldron_candidate import wrap as cauldron
from ..registered_shop_acquisitions.orrery_candidate import wrap as orrery
from ..registered_event_result_choices.edition import wrap as events
from ..registered_following_bell.candidate import wrap as bell
from ..registered_repeat_black_star.candidate import wrap as elite

parent_geometry=previous.parent_geometry
inherited=rules_for(previous.rules)
hand_start=inherited.index(hand)
picker_start=inherited.index(previous.previous.picker.wrap)
rules=(inherited[:hand_start]+(lethal,poison)+inherited[hand_start:picker_start]+
       (spore,cauldron,orrery,events,bell,elite)+inherited[picker_start:])
runtime,geometry,SilentA20=compose(parent_geometry,rules)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
