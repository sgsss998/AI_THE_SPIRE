"""Settle actual rewards from the three Fungi with measured inventory effects."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported,require
from ..mushroom_statue_loot import session as old
from ..registered_bandit_mask_loot.session import NEUTRAL,SPECIAL
from ...ordinary_pairs.reward_inventory.session import GAPS
from ...combat_rewards.session import CERAMIC,SOZU

game=old.game
IDOL=game.relic_id('GOLDEN_IDOL')
EGG=game.relic_id('MOLTEN_EGG')
MEASURED={game.relic_id(n) for n in ('RING_OF_THE_SNAKE','MOLTEN_EGG','THE_ABACUS','REGAL_PILLOW','NEOWS_LAMENT','RUNIC_PYRAMID',
    'GOLDEN_IDOL','VELVET_CHOKER','SOZU','BLUE_CANDLE','CERAMIC_FISH','DEAD_BRANCH')}
POTIONS={w for w,name in old.POT.items() if name in ('ANCIENT_POTION','POWER_POTION','POISON_POTION','REGEN_POTION','BLOCK_POTION')}
SUPPORTED=(NEUTRAL-SPECIAL)|MEASURED


def check_claims(provider,rows):
    frame=provider.peek();v=frame.base;held=dict(game.relics(v))
    for j,r in enumerate(rows[:-1]):
        kind,wire,upgrade=map(int,r[:3]);clone=provider.backend._env.clone()
        require(r[5] and clone.is_valid(81+j) and clone.step(81+j) and clone.steps==frame.step_count+1,'Unusable reward')
        expected=list(v[:112]);deck=game.deck(v)
        if kind==1:
            expected[22]+=1;expected[2]+=9*int(CERAMIC in held);deck+=((wire,upgrade),)
        elif kind==2:
            cell=32+2*int(v[23]);expected[23]+=1;expected[cell:cell+2]=[wire,0]
        elif kind==3:
            if SOZU not in held:expected[17]=wire
        elif kind==4:expected[2]+=wire
        after=tuple(clone.observe())
        require(after[:112]==tuple(expected) and game.deck(after)==deck,'Physical claim changed another asset')


class Reward(old.Mushroom):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();v=self.p.base
        relics=game.relics(v);held=set(dict(relics))
        require(0<len(held)==len(relics)<40 and held<=SUPPORTED and v[16]==2 and not any(v[17:22]),'Unmeasured carried inventory')
        self.rows=self._read()
        kinds=[int(r[0]) for r in self.rows]
        require(kinds in ([4,1,1,1,2,6],[4,1,1,1,2,3,6]) and self.rows[4][1]==old.MUSHROOM,
                'Unexpected Mushrooms reward layout')
        purse=int(self.rows[0][1])
        require((25<=purse<=38 if IDOL in held else 20<=purse<=30) and
                all(int(r[1]) in POTIONS for r in self.rows if r[0]==3),'Unmeasured purse or potion')
        check_claims(provider,self.rows)
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()


def install(engine):
    if getattr(engine,'_registered_fungi_rewards',False):return engine
    owner=engine._inner.delegate;previous=owner._capture
    def capture(source):
        prior=owner._prior;out=previous(source)
        if not prior or source.done or out.page!='REWARD_UNVERIFIED' or owner._reward is not None or prior.engine_steps+1!=source.engine_steps:return out
        v,w=prior.state.vector,source.state.vector
        if (v[4:10]!=(1,20,9,1,3,0) or w[4:10]!=(1,20,2,0,3,0) or v[3]!=w[3] or w[0]<=0
                or game.deck(v)!=game.deck(w) or set(dict(game.relics(v)))!=set(dict(game.relics(w)))):return out
        actors=old.enemy_receipt(owner._provider.backend._env,source.engine_steps)
        if len(actors)!=3 or any(m['id']!='FUNGI_BEAST' or m['hp'] or m['targetable'] or m['escaping'] or m['half_dead'] for m in actors):return out
        try:receipt=Reward(owner._provider,owner._delegate)
        except Unsupported:return out
        owner._reward=receipt
        return previous(source)
    owner._capture=capture;engine._registered_fungi_rewards=True
    return engine


def project(f,engine):
    r=engine._inner.delegate._reward
    if not isinstance(r,Reward) or not r.active or f.page not in ('COMBAT_REWARD','CARD_REWARD') or set(f.action_gaps)-GAPS:return f
    if r.p.step_count!=f.engine_steps or r.provider.peek()!=r.p or r.frame().policy.unknown_actions or r._read()!=r.rows:return f
    v=r.p.base;buttons={i for i,b in enumerate(f.supported_actions) if b}
    slots=v[17:17+int(v[16])]
    if (buttons!=set(r._actions) or set(slots)-POTIONS-{0} or any(70<=a<105 for a in buttons)
            or {105+i for i,n in enumerate(slots) if n}!={a for a in buttons if 105<=a<110}):return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
