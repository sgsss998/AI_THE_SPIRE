"""Settle Darkstone Periapt from an actual Dead Adventurer Sentry ambush, preserving an existing bottled attack."""
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_adventurer_rewards import session as old
from ...linked_loot import bottle
held={old.game.relic_id(k) for k in ('CURSED_KEY','BOTTLED_FLAME')}
dark=old.game.relic_id('DARKSTONE_PERIAPT')
check=bind(old.acquired,PASSIVE={dark})
class Ambush(old.Ambush):
    __init__=bind(old.Ambush.__init__,HELD=held,PASSIVE={dark})
    def _settled(self,kind,row,v,w,start,end):
        return kind=='relic' and check(v,w,int(row[1]),start,end)
def install(engine):
    if getattr(engine,'_registered_bottled_dead_adventurer',False):return engine
    engine._registered_bottled_dead_adventurer=True;owner=engine._inner.delegate;parent=owner._capture
    def capture(source):
        prior=owner._prior;frame=parent(source)
        if not prior or frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done:return frame
        v,w=prior.state.vector,source.state.vector
        if (v[5:10]!=(20,9,1,3,0) or w[5:10]!=(20,2,0,3,0) or w[0]<=0 or v[:6]!=w[:6] or w[4]!=1
            or old.game.deck(v)!=old.game.deck(w) or old.game.relics(v)!=old.game.relics(w) or set(dict(old.game.relics(v)))!=held
            or prior.engine_steps+1!=source.engine_steps or getattr(owner,'_carry_event',None)!=(v[3],old.carry.DEAD)):return frame
        env=engine._source._env;actors=old.combat.enemy_receipt(env,source.engine_steps)
        if [a['id'] for a in actors]!=['SENTRY']*3 or any(a['hp'] or a['escaping'] for a in actors):return frame
        bindings=[c for c in bottle.observer().deck(env) if c[3]]
        if len(bindings)!=1 or old.game.TYPES[str(bindings[0][0]-1)]!='ATTACK':return frame
        try:reward=Ambush(owner._provider,owner._delegate)
        except Unsupported:return frame
        owner._reward=reward;return parent(source)
    owner._capture=capture;return engine
project=bind(old.star.project,Stars=Ambush)
