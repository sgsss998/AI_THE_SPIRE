"""Recognize checked ordinary reward bundles, a Dead Adventurer fight and Cursed Key chest opening."""
from dataclasses import replace
from functools import lru_cache
from experiments.reward_ui_adapter.adapter import Unsupported,require
from silent_env.observation import schema
from ..event_results import session as events
from ..special_loot import session as cards
from ..treasure_claims import session as chest
from ..shop_range.followup.effects import Sequence
from ..shop_orrery.kernel import reader
from ..neow.verify import load_pools

def rid(n):return events.relic_id(n)
CURSED=rid('CURSED_KEY')
DEAD=schema()['enums']['Event']['DEAD_ADVENTURER']+1
UNUSUAL={rid(k) for k in ('PRAYER_WHEEL','CERAMIC_FISH','SOZU','SINGING_BOWL','BLOODY_IDOL','ECTOPLASM')}
INERT={rid(n) for n in ('RING_OF_THE_SNAKE','ORRERY','PANDORAS_BOX','TINY_CHEST','BUSTED_CROWN','CALIPERS','QUESTION_CARD')}
@lru_cache(maxsize=1)
def pool():return load_pools()[0]['curse']

class Bundle(cards.SpecialLoot):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();v=self.p.base
        held=set(dict(events.relics(v)));self.rows=self._read()
        require(held and held<=INERT and not held&UNUSUAL,'Unsupported reward modifier')
        expected=max(1,3+int(rid('QUESTION_CARD') in held)-2*int(rid('BUSTED_CROWN') in held))
        ks=[int(x[0]) for x in self.rows]
        require(ks.count(1)==expected and ks.count(4)==ks.count(6)==1 and len(ks)==expected+2
                and all(x[3]==0 for x in self.rows),'Expected one ordinary card bundle and a purse')
        self.bundle=None;self.memory=set();self.active=True;self._publish()
    def _read(self):return cards.rows_for(self.p,self.provider,rooms=(3,5))

class CarryMixin:
    def _capture(self,source):
        before=self._prior
        f=super()._capture(source)
        v=before.state.vector if before else ();w=source.state.vector
        if w[6:9]==(1,0,3):self._carry_event=(w[3],int(w[9]))
        if w[6:10]==(6,0,6,0) and CURSED in dict(events.relics(w)):
            self._carry_chest=(source.engine_steps,reader().random_state(self._provider.backend._env)[:3])
        if not before or f.page!='REWARD_UNVERIFIED' or self._reward is not None or before.engine_steps+1!=source.engine_steps:return f
        try:
            if (v[6:9] in ((9,1,5),(9,1,3)) and w[6:10]==(2,0,v[8],0) and v[1:2]==w[1:2]
                    and w[0]>0 and v[3:6]==w[3:6] and events.deck(v)==events.deck(w)
                    and [i for i,n in events.relics(v)]==[i for i,n in events.relics(w)] and
                    (v[8]==5 or getattr(self,'_carry_event',None)==(v[3],DEAD))):
                self._reward=Bundle(self._provider,self._delegate)
            elif v[6:10]==(6,0,6,0) and CURSED in dict(events.relics(v)) and getattr(self,'_carry_chest',(None,None))[0]==before.engine_steps:
                start=self._carry_chest[1];stream=Sequence(start);curse=pool()[stream.integer(len(pool()))]
                wire=list(self._provider.backend._backend.CARD_IDS).index(curse)+1
                expected=events.deck(v)+((wire,0),)
                require(reader().random_state(self._provider.backend._env)[:3]==stream.state() and events.deck(w)==expected
                        and w[22]==v[22]+1,'Wrong curse or card RNG state')
                # Compare all chest-opening fields to the normal contract, adapting only the proven gained curse.
                synthetic=list(v);synthetic[22]=w[22];synthetic[706:898]=w[706:898]
                adapted=replace(before,state=replace(before.state,vector=tuple(synthetic)))
                require(chest.opened(adapted,source),'Other unexpected chest-opening effects')
                self._reward=chest.Treasure(self._provider,self._delegate)
            else:return f
        except (Unsupported,ValueError):return f
        return super()._capture(source)

def project(f,engine):
    f=chest.project(f,engine)
    if f.page not in ('COMBAT_REWARD','CARD_REWARD') or set(f.action_gaps)-{'native_reward_legal_oracle_partial'}:return f
    owner=engine._inner.delegate._reward
    if isinstance(owner,Bundle) and owner.active and owner.p.step_count==f.engine_steps:
        v=owner.frame().policy
        if not v.unknown_actions and set(owner._actions)=={i for i,x in enumerate(f.supported_actions) if x}:
            return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
