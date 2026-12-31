"""Open ordinary loot when the carried relics have verified reward hooks and the physical rows settle."""
from pathlib import Path
import json
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..after_pickup import session as old
from ..advanced_choices import rewards as menus
from ..event_results import session as game
from ..reward_family import returned_gold as money
from ..linked_loot.purse import Amounts,LooterLoot
from ..combat_rewards import session as combat
from ..special_loot import session as bundles
from ..elite_claims.session import upgraded_rows

HOOKS=json.loads(Path(__file__).with_name('ORIGINAL.json').read_text())['active']
KNOWN={game.relic_id(k) for k,h in HOOKS.items() if not h}
Q=game.relic_id('QUESTION_CARD')
KNOWN.update({Q,combat.BUSTED,*old.EGGS})
SCOPE_EXCEPTIONS={game.relic_id(k) for k in ('PRISMATIC_SHARD','SINGING_BOWL','PRAYER_WHEEL','SOZU','ECTOPLASM','CERAMIC_FISH','BLOODY_IDOL')}
def eligible(v):
    items=game.relics(v);ks=set(dict(items))
    return 0<len(ks)==len(items)<40 and ks<=KNOWN and not ks&SCOPE_EXCEPTIONS

ended=_local_dependencies(combat.ended,inventory=eligible)
earned=_local_dependencies(money.earned,held=eligible)

def reads(p,provider):
    b=p.base;raw=provider.backend._current;ds=raw.choice_metadata['choices']
    require(raw.raw_base==b and raw.engine_steps==p.step_count and raw.packet_sha256==raw.choice_metadata['packet_sha256']
            and len(raw.packet_sha256)==64 and not p.event and b[5:10]==(20,2,0,5,0),'Unbound ordinary loot')
    rows=[]
    for j,d in enumerate(ds):
        k=322+6*j;r=b[k:k+6];ref=d['source_ref']
        require(d['described'] and d['slot']==ref['public_slot']==j and d['sim_action']==81+j and ref['base_offset']==k
                and ref['container']=='displayed_reward_actions' and d['parameters']==r[1:5] and d['kind']==r[0]
                and d['kind_name']=={1:'CARD',3:'POTION',4:'GOLD',6:'SKIP'}.get(r[0]) and d['legal']==r[5]==p.mask146[81+j]
                and r[3:5]==(0,0) and (r[0]==3 or r[5]) and (r[0]==1 or not r[2]),'Different native reward choice')
        if r[0]==1:
            identity=d['card_identity'];idx=int(r[1])-1
            require(identity['enum_id']==idx and identity['native_id']==provider.backend._backend.CARD_IDS[idx]
                    and identity['observation_id']==r[1] and r[2] in (0,1),'Unidentified physical card')
        rows.append(r)
    require(1<=len(rows)<=8 and rows[-1][:2]==(6,0) and not any(b[322+6*len(rows):706])
            and not any(p.mask146[81+len(rows):]),'Physical reward range changed')
    return rows

def check_all(provider,rows,double):
    env=provider.backend._env;v=provider.peek().base;deck=game.deck(v)
    for j,r in enumerate(rows):
        if r[0] not in (1,3,4) or (double and r[0]==4):continue
        clone=env.clone();a=81+j
        if r[0]==3 and not r[5]:
            require(not clone.is_valid(a) and all(v[17:17+int(v[16])]),'Unexpected disabled potion');continue
        require(clone.is_valid(a) and clone.step(a) and clone.steps==env.steps+1,'Reward failed to execute in its physical slot')
        w=tuple(clone.observe());want=list(v[:112]);newdeck=deck
        if r[0]==1:want[22]+=1;newdeck+=((int(r[1]),int(r[2])),)
        if r[0]==3:
            slot=next(i for i in range(int(v[16])) if not v[17+i]);want[17+slot]=r[1]
        if r[0]==4:want[2]+=r[1]
        require(w[:112]==tuple(want) and game.deck(w)==newdeck,'A carried relic changed another asset')

class Later(old.Ordinary):
    __init__=_local_dependencies(old.Ordinary.__init__,eligible=eligible)
    def _read(self):
        rows=reads(self.p,self.provider)
        require(rows==upgraded_rows(rows,dict(game.relics(self.p.base))),'Reward preview omits an egg upgrade')
        return rows

class Recovered(LooterLoot):
    def __init__(self,provider,core,owed):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=self._read()
        kinds=[r[0] for r in self.rows];held=dict(game.relics(self.p.base))
        count=max(1,3+int(Q in held)-2*int(combat.BUSTED in held))
        require(kinds[:2]==[4,4] and self.rows[0][1]==owed>0 and kinds.count(4)==2 and kinds.count(1)==count
                and kinds.count(3)<=1 and kinds.count(6)==1,'Wrong purse or cards')
        self.amounts=Amounts(provider,owed,self.rows[1][1]);self.bundle,self.memory,self.active=None,set(),True;self._publish()
    def _read(self):return Later._read(self)

class LaterMixin:
    def _capture(self,source):
        before=self._prior;observed=getattr(self,'_pickup_purses',None)
        f=super()._capture(source)
        if self._reward is not None or f.page!='REWARD_UNVERIFIED' or not ended(before,source):return f
        core=self._provider.backend._env
        proof=money.combat.r3.ordinary.observer().inspect(core);actors=proof['rows']
        if not actors or proof['steps']!=source.engine_steps or proof['in_battle'] or proof['alive'] or proof['queue'] or proof['card_queue']:return f
        if any(m['targetable'] or m['half_dead'] or (m['hp']>0)!=m['escaping'] for m in actors):return f
        owing=earned(before,source,observed,core)
        if any(m['id'] not in money.combat.MONSTERS for m in actors):return f
        if any(money.combat.MONSTERS[m['id']]+1 in money.THIEVES for m in actors) and owing is None:return f
        try:
            self._reward=owner=Recovered(self._provider,self._delegate,owing) if owing else Later(self._provider,self._delegate,all(m['escaping'] for m in actors))
            check_all(self._provider,owner.rows,bool(owing))
        except Unsupported:
            self._reward=None
            return f
        return super()._capture(source)

project=_local_dependencies(menus.project,SOURCES=menus.SOURCES+(Later,Recovered))
