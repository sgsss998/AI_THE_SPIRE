"""Restore checked public bindings after the witnessed three-Byrd Horn transition."""

from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..following_combat.session import decision_pages
from ..registered_death_lifecycle import horn, session as prior
from ..registered_reward_calibration_1206 import edition as baseline
from ..registered_rewards_and_guardian.composition import compose
from ..registered_three_shapes import core_entry


def three_grounded_byrds(world):
    rows = world["rows"]
    if len(rows) != 3 or any(row["id"] != "BYRD" or row["powers"].get("FLIGHT", 0) for row in rows):
        return False
    return horn.ordinary(world)


def install(owner):
    pages = decision_pages(owner)
    marker = "_grounded_byrd_horn_installed"
    if getattr(pages, marker, False):
        return owner
    saved = pages._death_lifecycle_horn
    same = bind(horn.same_lifecycle, ordinary=three_grounded_byrds)
    guarded = SimpleNamespace(
        **dict(vars(horn), ordinary=three_grounded_byrds, result=bind(horn.result, ordinary=three_grounded_byrds),
               same_lifecycle=same, continues=bind(horn.continues, same_lifecycle=same)))
    family = SimpleNamespace(**dict(vars(horn.family), COMPANIONS=frozenset({"BYRD"})))
    try:
        pages._death_lifecycle_horn = False
        bind(prior.install, horn=guarded, family=family)(owner)
    finally:
        pages._death_lifecycle_horn = saved
    setattr(pages, marker, True)
    return owner


session = SimpleNamespace(install=install, install_engine=prior.install_engine)
wrap = bind(core_entry.wrap, session=session, TAG="+three-grounded-byrds-horn-v1",
            FILES=("development_pairs/registered_byrd_horn_1207/edition.py",))
runtime, geometry, SilentA20 = compose(baseline.parent_geometry, baseline.rules + (wrap,))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
