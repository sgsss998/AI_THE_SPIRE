"""Keep the witnessed live target's bindings after Dagger Spray with Gremlin Horn."""

from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.observation import schema
from ..following_combat.session import decision_pages
from ..registered_centurion_horn_1207 import edition as baseline
from ..registered_death_lifecycle import horn, session as prior
from ..registered_rewards_and_guardian.composition import compose
from ..registered_three_shapes import core_entry


DAGGER_SPRAY = schema()["enums"]["CardId"]["DAGGER_SPRAY"] + 1
ROSTERS = {("BYRD", "CHOSEN"), ("SHELLED_PARASITE", "FUNGI_BEAST")}
COMPANIONS = frozenset(monster for roster in ROSTERS for monster in roster)


def witnessed_roster(world):
    rows = world["rows"]
    return (tuple(row["id"] for row in rows) in ROSTERS
            and rows[0]["targetable"] and horn.ordinary(world))


def area_slots(engine, world):
    if world["alive"] != 2:
        return ()
    hand, *_ = horn.cards(engine)
    return tuple(i for i, card in enumerate(hand) if card[0] == DAGGER_SPRAY)


def install(owner):
    pages = decision_pages(owner)
    marker = "_chosen_horn_installed"
    if getattr(pages, marker, False):
        return owner
    lifecycle = bind(horn.same_lifecycle, ordinary=witnessed_roster)
    guarded = SimpleNamespace(
        horn=horn.horn,
        ordinary=witnessed_roster,
        result=bind(horn.result, ordinary=witnessed_roster),
        same_lifecycle=lifecycle,
        continues=bind(horn.continues, same_lifecycle=lifecycle),
    )
    family = SimpleNamespace(**dict(vars(horn.family), COMPANIONS=COMPANIONS))
    active = pages._death_lifecycle_horn
    try:
        pages._death_lifecycle_horn = False
        bind(prior.install, horn=guarded, family=family)(owner, area_slots=area_slots, track_settled=True)
    finally:
        pages._death_lifecycle_horn = active
    setattr(pages, marker, True)
    return owner


session = SimpleNamespace(install=install, install_engine=prior.install_engine)
wrap = bind(core_entry.wrap, session=session, TAG="+witnessed-dagger-spray-horn-v3",
            FILES=("development_pairs/registered_chosen_horn_1207/edition.py",
                   "development_pairs/registered_death_lifecycle/session.py"))
runtime, geometry, SilentA20 = compose(baseline, (wrap,))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
