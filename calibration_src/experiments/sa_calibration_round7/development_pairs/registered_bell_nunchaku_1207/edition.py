"""Bind the curse preview and the three gifts witnessed in the new original run."""

from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.observation import schema
from ..registered_bandit_mask_loot import core_entry
from ..registered_boss_bell_gifts import session as bell
from ..registered_escape_swift_1207 import edition as baseline
from ..registered_rewards_and_guardian.composition import compose


GIFT_ORDER = bell.ids(("VAJRA", "TOXIC_EGG", "TINGSHA"))
PARTY = set(bell.ids(("RING_OF_THE_SNAKE", "NUNCHAKU", "CALLING_BELL")))
REGEN = schema()["enums"]["Potion"]["REGEN_POTION"] + 1
COUNTERS = dict.fromkeys(GIFT_ORDER, 0)
shelf = bind(bell.prior.old.shelf, PASSIVE=set(GIFT_ORDER))
check = bind(bell.check, COUNTERS=COUNTERS)


class WitnessedBell(bell.Gifts):
    initial = bind(bell.prior.old.Bell.__init__, shelf=shelf)
    __init__ = bind(bell.Gifts.__init__, PARTIES=(PARTY,), GIFTS={GIFT_ORDER}, BATTLERS={REGEN}, check=check)
    step = bind(bell.Gifts.step, shelf=shelf, check=check)


attach = bind(bell.prior.old.install, Bell=WitnessedBell)
project = bind(bell.prior.project, _project=bind(bell.prior.old.project, Bell=WitnessedBell), Reward=WitnessedBell)


def install_engine(engine):
    if not getattr(engine, "_witnessed_nunchaku_bell", False):
        attach(engine)
        engine._witnessed_nunchaku_bell = True
    return engine


session = SimpleNamespace(install=install_engine, project=project)
wrap = bind(core_entry.wrap, session=session, TAG="+bell-nunchaku-preview-v1",
            FILES=("development_pairs/registered_bell_nunchaku_1207/edition.py",))
runtime, geometry, SilentA20 = compose(
    baseline.baseline.baseline.parent_geometry,
    baseline.baseline.baseline.rules + (baseline.baseline.wrap, baseline.wrap, wrap))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
