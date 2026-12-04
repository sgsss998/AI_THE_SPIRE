"""Receipt-checked rewards from a cleared encounter, including indexed purses, multi-bundles and boss exits."""
from experiments.reward_ui_adapter.adapter import require, Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...boss_victory.session import BossReward
from ...elite_claims import session as elites
from ...advanced_choices import rewards as menus
from ...reward_carry import session as carry
from ...special_loot import session as cards
from ...later_combat_rewards import session as prev
from ...event_results import session as game
from ...neow.verify import load_pools
from ..session import Elite as PriorElite,BlockedAmounts,counter

SOZU,DARK,ABACUS,IDOL=(game.relic_id(k) for k in ('SOZU','DARKSTONE_PERIAPT','THE_ABACUS','GOLDEN_IDOL'))
AMOUNTS=prev.Amounts
ECTO=prev.combat.ECTO
def held(v):
    ks=set(dict(game.relics(v)))
    return (0<len(ks)==int(v[23])<40 and ks<=prev.KNOWN|{SOZU,DARK,ABACUS,ECTO} and not ks&(prev.SCOPE_EXCEPTIONS-{SOZU,cards.WHEEL,ECTO}))
owed=_local_dependencies(prev.money.earned,held=held)

def physical(provider,p):
    b=p.base
    raw=provider.backend._current
    require(raw.raw_base==b and p.step_count==raw.engine_steps and not p.event and len(raw.packet_sha256)==64
            and raw.packet_sha256==raw.choice_metadata['packet_sha256'] and b[5:8]==(20,2,0) and b[8] in (3,4,5,7),'Unbound room rewards')
    rows=[]
    for i,d in enumerate(raw.choice_metadata['choices']):
        k=322+6*i;r=b[k:k+6];ref=d['source_ref'];typ=int(r[0])
        require(d['described'] and d['sim_action']==81+i and d['slot']==ref['public_slot']==i and ref['base_offset']==k
                and ref['container']=='displayed_reward_actions' and d['parameters']==r[1:5] and d['kind']==typ
                and d['kind_name']=={1:'CARD',2:'RELIC',3:'POTION',4:'GOLD',6:'SKIP'}.get(typ) and d['legal']==p.mask146[81+i]==r[5]
                and (typ==3 or r[5]) and not r[4] and (typ==1 or r[2:4]==(0,0)),'Unverified reward identity')
        if typ==1:
            identity=d['card_identity'];wire=int(r[1])
            require(identity['observation_id']==wire and identity['enum_id']==wire-1 and
                    identity['native_id']==provider.backend._backend.CARD_IDS[wire-1] and r[2] in (0,1) and r[3] in (0,1)
                    and game.TYPES[str(wire-1)]!='CURSE','Unknown reward card or group')
        rows.append(r)
    require(rows and rows[-1]==(6,0,0,0,0,1) and not any(b[322+6*len(rows):706]) and not any(p.mask146[81+len(rows):])
            and all(sum(r[0]==t for r in rows)<=1 for t in (2,3,6)) and len(rows)<=14
            and rows==elites.upgraded_rows(rows,dict(game.relics(b))),'Additional goods or wrong previewed upgrades')
    return rows

class Room(cards.SpecialLoot):
    def __init__(self,provider,core,groups=1,purses=1):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.rows=self._read();v=self.p.base
        ids=dict(game.relics(v))
        width=max(1,3+int(prev.Q in ids)-2*int(prev.combat.BUSTED in ids))
        require(held(v) and cards.card_groups(self.rows)==list(range(groups)) and all(sum(r[0]==1 and r[3]==g for r in self.rows)==width for g in range(groups))
                and sum(r[0]==4 for r in self.rows)==purses and not any(r[0]==2 for r in self.rows)
                and not (SOZU in ids and any(r[0]==3 for r in self.rows)), 'Unknown actual card, potion or wallet effect')
        blocked=ECTO in ids
        prev.check_all(provider,self.rows,purses==2 or blocked)
        if blocked and purses==1:
            j=next(j for j,r in enumerate(self.rows) if r[0]==4)
            trial=provider.backend._env.clone()
            require(trial.is_valid(81+j) and trial.step(81+j) and tuple(trial.observe()[:112])==v[:112]
                    and game.deck(trial.observe())==game.deck(v), 'Ectoplasm wallet changed')
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()
    def _read(self):return physical(self.provider,self.p)
    def step(self,a,*,token):
        if self.choices.get(a,(None,))[0]!='gold' or ECTO not in dict(game.relics(self.p.base)):
            return super().step(a,token=token)
        require(self.active and token==self.token and self.p==self.provider.peek(),'Expired blocked gold')
        self.active=False
        prev_packet=self.p
        _,j=self.choices[a];remaining=self.rows.copy();remaining.pop(j)
        self.p=self.provider.step(81+j);self.rows=self._read()
        require(self.p.step_count==prev_packet.step_count+1 and self.p.base[:322]==prev_packet.base[:322]
                and self.p.base[706:]==prev_packet.base[706:] and self.rows==remaining,'Ectoplasm affected other assets')
        self.active=True;self._publish();return self.view

class BigPurse(prev.LooterLoot):
    def __init__(self,provider,core,amount):
        rs=physical(provider,provider.peek())
        require(rs[0][:2]==(4,amount) and rs[1][0]==4,'Wrong stolen purse identity')
        self.amounts=(BlockedAmounts if ECTO in dict(game.relics(provider.peek().base)) else AMOUNTS)(provider,amount,rs[1][1])
        groups=2 if cards.WHEEL in dict(game.relics(provider.peek().base)) else 1
        Room.__init__(self,provider,core,groups=groups,purses=2)
    _read=Room._read

class Boss(BossReward):
    def __init__(self,provider,core):
        Room.__init__(self,provider,core)
        require(ECTO not in dict(game.relics(self.p.base)),'Boss Ectoplasm needs its own settlement')
        v=self.p.base;names=provider.backend._backend.CARD_IDS
        rare=set(load_pools()[0]['rare'])
        gold=next(r[1] for r in self.rows if r[0]==4)
        vals=[int((100+n)*.75+.5) for n in range(-5,6)]
        if IDOL in dict(game.relics(v)):vals=[int(1.25*x+0.5) for x in vals]
        require(all(names[int(r[1])-1] in rare for r in self.rows if r[0]==1) and gold in vals,'Wrong boss rarity or A20 boss purse')
    _read=Room._read

class Elite(PriorElite):
    def _read(self):return physical(self.provider,self.p)

def enemy_receipt(env,step):
    proof=prev.money.combat.r3.ordinary.observer().inspect(env)
    actors=proof['rows']
    if (not actors or proof['steps']!=step or proof['in_battle'] or proof['alive'] or proof['queue'] or proof['card_queue']
            or any(m['targetable'] or m['half_dead'] or (m['hp']>0)!=bool(m['escaping']) for m in actors)):
        return ()
    return actors

def install(engine):
    owner=engine._inner.delegate;previous=owner._capture
    def capture(source):
        old=owner._prior;money=getattr(owner,'_pickup_purses',None)
        f=previous(source)
        if f.page!='REWARD_UNVERIFIED' or owner._reward is not None or not old or old.engine_steps+1!=source.engine_steps or source.done:return f
        v,w=old.state.vector,source.state.vector;room=v[8]
        if (w[0]<=0 or v[5:8]!=(20,9,1) or w[5:10]!=(20,2,0,room,0) or v[3:6]!=w[3:6] or game.deck(v)!=game.deck(w)
                or [k for k,_ in game.relics(v)]!=[k for k,_ in game.relics(w)] or not held(w)):return f
        env=owner._provider.backend._env
        actors=enemy_receipt(env,source.engine_steps)
        if not actors:return f
        provider,core=owner._provider,owner._delegate
        try:
            if room==5:
                n=owed(old,source,money,env)
                if any(m['id'] in ('LOOTER','MUGGER') for m in actors) and n is None:return f
                reward=BigPurse(provider,core,n) if n else Room(provider,core,2 if cards.WHEEL in dict(game.relics(w)) else 1,int(not all(m['escaping'] for m in actors)))
            elif room==7 and v[4] in (1,2):reward=Boss(provider,core)
            elif room==3 and getattr(owner,'_carry_event',None)==(v[3],carry.DEAD):reward=Room(provider,core)
            elif room==4:
                reward=Elite(provider,core);idx=reward.choices.get(reward.relic_control)
                if not idx:return f
                j=idx[1];rid=reward.rows[j][1]
                if rid not in counter:return f
                trial=env.clone()
                if not trial.is_valid(81+j) or not trial.step(81+j):return f
                after=tuple(trial.observe())
                require(after[:6]==w[:6] and after[10:23]==w[10:23] and after[24:26]==w[24:26]
                        and game.relics(after)==game.relics(w)+((rid,counter[rid]),) and game.deck(after)==game.deck(w),'Relic changed other assets')
                prev.check_all(provider,reward.rows,False)
            else:return f
        except Unsupported:return f
        owner._reward=reward
        return previous(source)
    owner._capture=capture
    return engine

verify_menu=_local_dependencies(menus.project,SOURCES=menus.SOURCES+(Boss,Room,BigPurse))
def project(f,e):return verify_menu(elites.project(f,e),e)
