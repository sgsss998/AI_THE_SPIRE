"""Combine the paid shop, lethal combat and picker rules before their timing observers."""
from ..registered_reward_and_selection import edition as core
from ..registered_rewards_and_guardian import edition as victory, composition
from ..registered_boss_and_shop import edition as shop
from ..registered_dagger_roster import integration
from ..registered_burning_bottle.candidate import wrap as burning
from ..registered_calendar_jaw_loot.candidate import wrap as calendar
from ..registered_death_queue_families.candidate import wrap as block
from ..registered_shop_acquisitions.candidate import wrap as instant
from ..registered_permanent_picker_belt import edition as picker, flights

parent_geometry = core.parent
rules = (
    core.ranwid, core.liquid, core.bark, core.swift, core.brew, core.chest, core.transform,
    core.mushrooms, core.black_star, core.single_elite, core.horn, core.selection,
    victory.adventurer, victory.bowl, victory.guardian, shop.stone, shop.split, shop.shop,
    burning, calendar, block, instant, picker.wrap, core.flight, core.exhaust, flights.wrap,
)
runtime, geometry, SilentA20 = composition.compose(parent_geometry, rules)
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
