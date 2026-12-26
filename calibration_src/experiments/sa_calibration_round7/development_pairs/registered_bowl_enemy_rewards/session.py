"""Keep stolen gold independent of normal gold while exposing both card rewards and Singing Bowl."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import require,Unsupported,Frame
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...development_rewards import session as earlier
from ...development_rewards.encounters import session as room
from ...event_results import session as game
from ...special_loot import session as cards
from ..registered_looter_bowl import session as base
from ..registered_elite_generation import session as star

PARTIES=tuple({game.relic_id(r) for r in items} for items in [
    ('ECTOPLASM','UNCEASING_TOP','SINGING_BOWL'),('ECTOPLASM','HORN_CLEAT','SINGING_BOWL'),('SOZU','SINGING_BOWL'),
    ('RUNIC_DOME','SINGING_BOWL'),('CALLING_BELL','SINGING_BOWL','BRONZE_SCALES','GIRYA')])
MONSTERS=(['BLUE_SLAVER'],['SPIKE_SLIME_M','LOOTER'],['JAW_WORM','ACID_SLIME_M'],['LOOTER'])

def eligible(v):
    return set(dict(game.relics(v))) in PARTIES and len(dict(game.relics(v)))==v[23] and v[16]==2
physical=bind(base.verified_rows,eligible=eligible,POT={21,36,40})
earned=bind(room.owed,held=eligible)

class Bowl(cards.SpecialLoot):
    def __init__(self,provider,core,amount):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=self._read();v=self.p.base
        purses=[int(r[1]) for r in self.rows if r[0]==4]
        require(len(purses)==1+bool(amount) and 10<=purses[-1]<=20 and (not amount or amount==purses[0])
                and not any(v[17:22]) and self.rows[-1][0]==14 and sum(r[0]==1 for r in self.rows)==3,
                'Unmatched number of purses, stolen amount, potion or card alternative')
        self.amounts=(earlier.BlockedAmounts if room.ECTO in dict(game.relics(v)) else room.AMOUNTS)(provider,*purses) if amount else None
        self.bundle,self.memory,self.active=None,set(),True;self._publish()
    def _read(self):return physical(self.provider,self.p)
    def _publish(self):
        super()._publish()
        if self.bundle is not None or self.amounts is None:return
        v=list(self.view.policy.base1761)
        for j,(amount,mark) in enumerate(self.amounts.gold):
            k=322+6*j;require(v[k:k+3]==[4,amount,0],'Wrong display position for the recovered purse')
            v[k+2]=mark
        self.view=Frame(self.token,replace(self.view.policy,base1761=tuple(v)))
    def step(self,aid,*,token):
        op,j=self.choices.get(aid,(None,None))
        if op!='gold':return super().step(aid,token=token)
        require(self.active and token==self.token and self.provider.peek()==self.p,'Expired purse')
        self.active=False;before=self.p;v=before.base;expected=list(v[:112]);remaining=self.rows[:j]+self.rows[j+1:]
        if room.ECTO not in dict(game.relics(v)):expected[2]+=self.rows[j][1]
        if self.amounts is not None:self.amounts.claim(j,self.core);self.p=self.provider.peek()
        else:self.p=self.provider.step(81+j)
        self.rows=self._read()
        require(self.p.step_count==before.step_count+1 and self.p.base[:112]==tuple(expected)
                and game.deck(v)==game.deck(self.p.base) and self.rows==remaining,'Wrong wallet or unrelated reward consumed')
        self.active=True;self._publish();return self.view

def install(engine):
    if getattr(engine,'_registered_ordinary_bowl',False):return engine
    owner=engine._inner.delegate;previous=owner._capture;engine._registered_ordinary_bowl=True
    def capture(source):
        before=owner._prior;watch=getattr(owner,'_pickup_purses',None);f=previous(source);w=source.state.vector
        if not before or f.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done or not eligible(w):return f
        v=before.state.vector
        if (v[5:10]!=(20,9,1,5,0) or w[5:10]!=(20,2,0,5,0) or v[3:6]!=w[3:6] or not w[0]
                or source.engine_steps!=before.engine_steps+1 or game.deck(v)!=game.deck(w) or game.relics(v)!=game.relics(w)):return f
        env=engine._source._env;actors=room.enemy_receipt(env,source.engine_steps)
        if [m['id'] for m in actors] not in MONSTERS or any(m['hp'] or m['escaping'] for m in actors):return f
        amount=earned(before,source,watch,env) if any(m['id']=='LOOTER' for m in actors) else 0
        if amount is None:return f
        try:owner._reward=Bowl(owner._provider,owner._delegate,amount)
        except Unsupported:return f
        return previous(source)
    owner._capture=capture;return engine
project=bind(star.project,Stars=Bowl)
