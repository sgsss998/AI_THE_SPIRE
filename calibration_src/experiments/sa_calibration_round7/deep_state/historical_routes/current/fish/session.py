"""A bound rare boss pack pays Ceramic Fish once and preserves a spent Neow's Lament."""
from types import SimpleNamespace
from experiments.reward_ui_adapter.adapter import Unsupported, require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .....development_rewards.encounters import session as room
from .....combat_rewards import session as combat
from .....linked_loot.purse import LooterLoot
from .....deep_state.ecto_boss.session import Boss as Purse
from .....development_rewards.late_gaps import box_ecto

FISH = combat.CERAMIC
LAMENT = room.game.relic_id('NEOWS_LAMENT')

def allowed(v):
    held=dict(room.game.relics(v))
    if FISH not in held and LAMENT not in held:return False
    return (0<len(held)==int(v[23])<40 and held.get(LAMENT,0)==0
            and not set(held)-(room.prev.KNOWN|{LAMENT,FISH,room.ECTO})
            and not (set(held)&(room.prev.SCOPE_EXCEPTIONS-{FISH,room.ECTO})))

def branches(provider,rows,blocked):
    packet=provider.peek()
    initial=packet.base
    held=dict(room.game.relics(initial))
    # The shared checker independently executes each gold/potion clone. Cards may now pay nine gold.
    room.prev.check_all(provider,[r if r[0]!=1 else (0,*r[1:]) for r in rows],blocked)
    for j,card in enumerate(rows):
        if card[0]!=1:continue
        clone=provider.backend._env.clone()
        require(clone.is_valid(81+j) and clone.step(81+j) and clone.steps==packet.step_count+1,'Rare card row unavailable')
        actual=tuple(clone.observe());expected=list(initial[:112])
        expected[22]+=1;expected[2]+=9*int(FISH in held and room.ECTO not in held)
        require(actual[:112]==tuple(expected) and room.game.deck(actual)==room.game.deck(initial)+((int(card[1]),int(card[2])),),
                'Unexpected Fish payout, card instance, or asset change')

class Stock(room.Room):
    __init__=bind(room.Room.__init__,held=allowed,prev=SimpleNamespace(Q=room.prev.Q,combat=combat,check_all=branches))

class Boss(room.Boss):
    __init__=bind(Purse.__init__,box_ecto=SimpleNamespace(Blocked=Stock))
    def step(self,a,*,token):
        op=self.choices.get(a,(None,))[0];held=dict(room.game.relics(self.p.base))
        if op=='card' and FISH in held and room.ECTO not in held:return LooterLoot.step(self,a,token=token)
        if op=='gold' and room.ECTO in held:return room.Room.step(self,a,token=token)
        return super().step(a,token=token)

def install(engine):
    owner=engine._inner.delegate;parent=owner._capture
    def capture(source):
        before=owner._prior;out=parent(source)
        if (before is None or source.done or out.page!='REWARD_UNVERIFIED' or owner._reward is not None
                or before.engine_steps+1!=source.engine_steps):return out
        v,w=before.state.vector,source.state.vector
        if (v[3:6]!=w[3:6] or v[6:10]!=(9,1,7,0) or w[6:10]!=(2,0,7,0) or w[4] not in (1,2)
                or w[0]<=0 or room.game.deck(v)!=room.game.deck(w) or list(dict(room.game.relics(v)))!=list(dict(room.game.relics(w)))
                or not allowed(w) or not room.enemy_receipt(engine._source._env,source.engine_steps)):return out
        try:verified=Boss(owner._provider,owner._delegate)
        except Unsupported:return out
        owner._reward=verified
        return parent(source)
    owner._capture=capture
    return engine

project=bind(room.menus.project,SOURCES=room.menus.SOURCES+(Boss,))
