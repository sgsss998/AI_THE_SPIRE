"""Admit the Automaton's real rare reward after its death retires both Bronze Orbs."""
from types import SimpleNamespace
from silent_env.observation import schema
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .....death_family import session as battle
from .....development_rewards.encounters import session as room
from .....deep_state.ecto_boss.session import Boss as Pay
from ..fish import session as fish

BOX = room.game.relic_id('PANDORAS_BOX')
FAN = room.game.relic_id('ORNAMENTAL_FAN')
NAMES = ('BRONZE_ORB','BRONZE_AUTOMATON','BRONZE_ORB')

def retired(prior,witness):
    v=prior.state.vector
    if (v[4:10]!=(2,20,9,1,7,0) or v[1770]!=3 or witness['steps']!=prior.engine_steps+1
            or witness['in_battle'] or witness['undecided'] or witness['input'] or witness['queue'] or witness['card_queue']
            or witness['physical_order']!=[0,1,2] or [m['id'] for m in witness['rows']]!=list(NAMES)):return False
    old=battle.r3.ordinary.rows(v)[:3];actors=witness['rows']
    if any((r[0],r[2])!=(battle.MONSTERS[n]+1,m['max']) or m['escaping'] or m['half_dead'] or m['will_escape']
           for n,r,m in zip(NAMES,old,actors)):return False
    if not (old[1][1]>0 and old[1][6] and old[1][battle.STATUS['MINION_LEADER']]
            and actors[1]['hp']==0 and not actors[1]['targetable']):return False
    orbs=[(old[i],actors[i]) for i in (0,2)]
    return (witness['alive']==sum(m['hp']>0 for _,m in orbs)>0 and all(
            r[1]==m['hp'] and r[3]==m['block'] and bool(r[6])==m['targetable']==(m['hp']>0)
            and (not m['hp'] or m['powers'].get('MINION')==1) for r,m in orbs))

def inventory(v):
    known=set(room.prev.KNOWN)|{fish.LAMENT,fish.FISH,room.ECTO,BOX}
    held=dict(room.game.relics(v))
    return (0<len(held)==int(v[23])<40 and set(held)<=known and held.get(fish.LAMENT,0)==0
            and not set(held)&(room.prev.SCOPE_EXCEPTIONS-{fish.FISH,room.ECTO})
            and not (BOX in held and any(card[0] in STARTERS for card in room.game.deck(v))))
STARTERS={schema()['enums']['CardId'][k]+1 for k in ('STRIKE_GREEN','DEFEND_GREEN')}
class Stock(room.Room):
    __init__=bind(room.Room.__init__,held=inventory,prev=SimpleNamespace(Q=room.prev.Q,combat=fish.combat,check_all=fish.branches))
class Boss(fish.Boss):
    __init__=bind(Pay.__init__,box_ecto=SimpleNamespace(Blocked=Stock))

def install(engine):
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        prior=owner._prior;out=old(source)
        if (prior is None or out.page!='REWARD_UNVERIFIED' or owner._reward is not None or prior.engine_steps+1!=source.engine_steps or source.done):return out
        v,w=prior.state.vector,source.state.vector
        if (v[3:6]!=w[3:6] or v[4:10]!=(2,20,9,1,7,0) or w[6:10]!=(2,0,7,0) or w[0]<=0 or not inventory(w)
                or room.game.deck(v)!=room.game.deck(w) or tuple((k,0 if k==FAN else n) for k,n in room.game.relics(v))!=room.game.relics(w)):return out
        if not retired(prior,battle.r3.ordinary.observer().inspect(engine._source._env)):return out
        try:reward=Boss(owner._provider,owner._delegate)
        except Unsupported:return out
        owner._reward=reward
        return old(source)
    owner._capture=capture
    return engine

project=bind(room.menus.project,SOURCES=room.menus.SOURCES+(Boss,))
