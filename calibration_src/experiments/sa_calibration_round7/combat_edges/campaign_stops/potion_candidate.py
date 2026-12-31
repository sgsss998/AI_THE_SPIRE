from dataclasses import replace
from .skills import candidate as base
from .match_potions import MatchPotionMixin
TAG="+match-drinks"
class Engine(MatchPotionMixin,base.Engine):pass
def make_engine(**kw):return base.base.install(base.base.configure(Engine(**kw)))
def make_session(engine=None):return base.make_session(make_engine() if engine is None else engine)
