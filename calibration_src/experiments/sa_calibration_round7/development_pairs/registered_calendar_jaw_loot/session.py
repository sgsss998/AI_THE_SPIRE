"""Allow the real post-calendar loot only when the sole queued card is the original unresolved Regret."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.reward_ui_adapter.adapter import Unsupported
from ...death_family.thief_rewards.observation.build import build
from ...development_rewards.encounters import session as rooms
from ...event_results import session as game
from ..registered_elite_generation import session as stars

CALENDAR = game.relic_id("STONE_CALENDAR")
PARTY = {game.relic_id(x) for x in ("RING_OF_THE_SNAKE","STONE_CALENDAR","FROZEN_EGG","PEAR")}

@lru_cache
def witness():
    with TemporaryDirectory() as tmp:
        return build(tmp,Path(__file__).with_name("queue.cpp"),"_registered_calendar_queue")

def eligible(v):
    return len(game.relics(v)) == len(PARTY) == v[23] and set(dict(game.relics(v))) == PARTY

class CalendarRoom(rooms.Room):
    __init__ = bind(rooms.Room.__init__,held=eligible)

def install(engine):
    if getattr(engine,"_registered_calendar_loot",False):
        return engine
    engine._registered_calendar_loot = True
    owner = engine._inner.delegate
    previous = owner._capture

    def capture(source):
        old = owner._prior
        frame = previous(source)
        if not old or owner._reward is not None or frame.page != "REWARD_UNVERIFIED" or source.done:
            return frame
        v, w = old.state.vector, source.state.vector
        if (old.engine_steps+1 != source.engine_steps or v[5:10] != (20,9,1,5,0)
                or w[5:10] != (20,2,0,5,0) or not eligible(w) or v[:6] != w[:6]
                or game.deck(v) != game.deck(w) or dict(game.relics(v)).get(CALENDAR) != 8
                or tuple((k,0 if k == CALENDAR else n) for k,n in game.relics(v)) != game.relics(w)):
            return frame
        env = engine._source._env
        if not witness().victory_with_queued_regret(env,source.engine_steps):
            return frame
        actors = rooms.prev.money.combat.r3.ordinary.observer().inspect(env)["rows"]
        if [a["id"] for a in actors] != ["JAW_WORM","SPIKE_SLIME_M"] or any(
                a["hp"] or a["escaping"] or a["half_dead"] or a["targetable"] for a in actors):
            return frame
        try:
            owner._reward = CalendarRoom(owner._provider,owner._delegate)
        except Unsupported:
            return frame
        return previous(source)

    owner._capture = capture
    return engine

project = bind(stars.project,Stars=CalendarRoom)
