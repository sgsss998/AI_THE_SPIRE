"""Keep Mystic targetable after the witnessed Centurion and Gremlin Horn settlement."""

from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..following_combat.session import decision_pages
from ..registered_bell_nunchaku_1207 import edition as baseline
from ..registered_death_lifecycle import horn, session as prior
from ..registered_rewards_and_guardian.composition import compose
from ..registered_three_shapes import core_entry


def centurion_and_mystic(world):
    rows = world["rows"]
    return ([row["id"] for row in rows] == ["CENTURION", "MYSTIC"]
            and rows[1]["targetable"] and horn.ordinary(world))


def install(owner):
    pages = decision_pages(owner)
    marker = "_centurion_horn_installed"
    if getattr(pages, marker, False):
        return owner

    same_lifecycle = bind(horn.same_lifecycle, ordinary=centurion_and_mystic)
    guarded = SimpleNamespace(
        horn=horn.horn,
        ordinary=centurion_and_mystic,
        result=bind(horn.result, ordinary=centurion_and_mystic),
        same_lifecycle=same_lifecycle,
        continues=bind(horn.continues, same_lifecycle=same_lifecycle),
    )
    family = SimpleNamespace(**dict(vars(horn.family), COMPANIONS=frozenset({"CENTURION", "MYSTIC"})))
    active = pages._death_lifecycle_horn
    try:
        pages._death_lifecycle_horn = False
        bind(prior.install, horn=guarded, family=family)(owner)
    finally:
        pages._death_lifecycle_horn = active
    setattr(pages, marker, True)
    return owner


session = SimpleNamespace(install=install, install_engine=prior.install_engine)
wrap = bind(core_entry.wrap, session=session, TAG="+centurion-mystic-horn-v1",
            FILES=("development_pairs/registered_centurion_horn_1207/edition.py",))
runtime, geometry, SilentA20 = compose(baseline, (wrap,))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
