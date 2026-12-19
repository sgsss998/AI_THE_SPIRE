"""Combine independently checked Act III settlement, campfire smithing and the physical Sentry moves."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import living_relics, event_relic_balances, sources_and_offers, sentry_receipts as parent
from .deep_state.guardian_shapes import session as guardian
from .deep_state.large_slime import session as split
from .deep_state.late_smith import session as smith
from .deep_state.darkling_poison import session as poison
from .deep_state.darkling_mixed import session as mixed
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG = "+r7-city-and-endgame-v52"
living_session = _local_dependencies(living_relics.make_session, shapes=guardian)


def make_engine(*, neow_curse_timing="settled"):
    original = parent.make_engine(neow_curse_timing=neow_curse_timing)
    return mixed.install(poison.install(smith.install(original)))


class Session(Projected):
    def project(self, frame):
        return replace(frame, state=replace(frame.state, state_version=frame.state.state_version+TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    living = split.attach(living_session(engine))
    events = sources_and_offers.Session(event_relic_balances.Session(living,engine),engine)
    sentries = parent.Session(parent.sentries.Session(events),engine)
    return Session(sentries,engine)


def interface_signature():
    files = ("city_and_endgame.py", "deep_state/guardian_shapes/session.py","deep_state/large_slime/session.py",
             "deep_state/late_smith/session.py","deep_state/late_smith/upgrade.py","deep_state/darkling_poison/session.py",
             "deep_state/darkling_mixed/session.py")
    return version(parent.interface_signature(),make_session,TAG,files)
