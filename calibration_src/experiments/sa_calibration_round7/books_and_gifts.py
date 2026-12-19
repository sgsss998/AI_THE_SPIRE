"""Settle the original Cursed Tome random draw, Neow relic gifts and old physical chests."""
from dataclasses import replace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import bonfire_offerings, city_claims, combat_and_opening as parent
from .cursed_tome import session as tome
from .grid_controls import bonfire
from .opening_inventory import version
from .reward_options import gifts, legacy_chests

TAG = "+r7-books-and-gifts-v33"


class Setup(tome.TomeMixin,gifts.GiftMixin,legacy_chests.OlderTreasureMixin,city_claims.Setup):
    pass


class Engine(city_claims.Engine):
    setup_class = Setup


build = _local_dependencies(city_claims.make_engine,build=_local_dependencies(city_claims.build,Engine=Engine))


def make_engine(*, neow_curse_timing="settled"):
    return bonfire.install(tome.install(build(neow_curse_timing=neow_curse_timing)))


class Session(bonfire_offerings.Session):
    def project(self,frame):
        f = tome.project(gifts.project(legacy_chests.core.project(frame,self.engine),self.engine),self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "books_and_gifts.py","cursed_tome/session.py","cursed_tome/books.cpp",
        "reward_options/gifts.py","reward_options/legacy_chests.py",
    ))
