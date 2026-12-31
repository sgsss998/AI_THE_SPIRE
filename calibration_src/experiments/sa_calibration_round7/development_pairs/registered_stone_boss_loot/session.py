"""Bind Act I rare-card rewards and the subsequent chest when holding Philosopher's Stone."""
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_hexaghost_reward import session as earlier
from ...development_rewards.encounters import session as room
from ...event_results import session as game
PARTIES=({game.relic_id(k) for k in ('PHILOSOPHERS_STONE','TINY_CHEST')},
         {game.relic_id(k) for k in ('PHILOSOPHERS_STONE','AKABEKO','ORICHALCUM','BOTTLED_TORNADO')})
ROSTERS=(['SPIKE_SLIME_M','SPIKE_SLIME_M','ACID_SLIME_M','ACID_SLIME_M'],['THE_GUARDIAN'])
def eligible(v):
    items=game.relics(v)
    return v[3:6]==(16,1,20) and len(items)==len(dict(items))==v[23] and set(dict(items)) in PARTIES
class Goods(room.Room):
    __init__=bind(room.Room.__init__,held=eligible)
class Award(room.Boss):
    __init__=bind(room.Boss.__init__,Room=Goods)
def install(engine):
    if getattr(engine,'_stone_boss_award',False):return engine
    engine._stone_boss_award=True;owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        prior=owner._prior;f=old(source)
        if (f.page!='REWARD_UNVERIFIED' or owner._reward is not None or prior is None or source.done
                or prior.engine_steps+1!=source.engine_steps):return f
        v,w=prior.state.vector,source.state.vector
        if (v[6:10]!=(9,1,7,0) or w[6:10]!=(2,0,7,0) or not w[0] or v[3:6]!=w[3:6] or not eligible(w)
                or game.deck(v)!=game.deck(w) or game.relics(v)!=game.relics(w)):return f
        actors=room.enemy_receipt(engine._source._env,source.engine_steps)
        if [a['id'] for a in actors] not in ROSTERS or any(a['hp'] or a['escaping'] for a in actors):return f
        try:owner._reward=Award(owner._provider,owner._delegate)
        except Unsupported:return f
        return old(source)
    owner._capture=capture;return engine
project=bind(earlier.project,Award=Award)
