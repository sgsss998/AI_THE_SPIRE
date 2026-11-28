"""Track a single killed Looter's actual stolen gold separately from its normal gold roll."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import require,Unsupported,Frame
from experiments.stolen_gold193.session import NongoldProvider
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..combat_edges.boss_purse import session as old
from ..special_loot.session import SpecialLoot
from ..combat_rewards import session as ordinary
from ..event_results import session as events


class Amounts(NongoldProvider):
    def __init__(self,provider,stolen,regular):
        self.raw=provider;self.gold=[(stolen,1),(regular,0)]
        self.peek()


class LooterLoot(SpecialLoot):
    def __init__(self,provider,core,amount):
        self.provider=provider;self.core=core;self.p=provider.peek()
        self.layout=object.__new__(ordinary.Controls)
        self.layout.provider=provider;self.layout.baseline=ordinary.event_ids(self.p.base)
        self.rows=self._read()
        require([r[0] for r in self.rows][:2]==[4,4] and self.rows[0][1]==amount>0 and sum(r[0]==4 for r in self.rows)==2
                and sum(r[0]==1 for r in self.rows)==3 and sum(r[0]==3 for r in self.rows)<2 and self.rows[-1][0]==6,
                'Wrong Looter purse or card bundle')
        require(ordinary.ECTO not in dict(events.relics(self.p.base)),'Ectoplasm requires a different receipt')
        self.amounts=Amounts(provider,amount,self.rows[1][1])
        self.bundle=None;self.memory=set();self.active=True;self._publish()

    def _read(self):
        return self.layout._rows(self.p)

    def _publish(self):
        super()._publish()
        if self.bundle is None:
            v=list(self.view.policy.base1761)
            for i,(amount,mark) in enumerate(self.amounts.gold):
                j=322+6*i
                require(v[j:j+3]==[4,amount,0],'Displayed gold purse changed order')
                v[j+2]=mark
            self.view=Frame(self.token,replace(self.view.policy,base1761=tuple(v)))

    def step(self,aid,*,token):
        require(self.active and token==self.token and self.p==self.provider.peek() and aid in self.choices,'Expired Looter reward')
        op,j=self.choices[aid];before=self.p;v=before.base;held=dict(events.relics(v))
        if op=='gold':
            self.active=False
            self.amounts.claim(j,self.core);self.p=self.provider.peek();self.rows=self._read()
            self.active=True;self._publish();return self.view
        if not ((op=='card' and ordinary.CERAMIC in held) or (op=='potion' and ordinary.SOZU in held)):
            return super().step(aid,token=token)
        self.active=False
        self.p=self.provider.step(81+j);w=self.p.base
        expect=list(v[:112]);deck=events.deck(v);remaining=self.rows.copy()
        if op=='card':
            x=self.rows[j];expect[2]+=9;expect[22]+=1;deck+=((int(x[1]),int(x[2])),)
            remaining=[r for r in remaining if r[0]!=1]
            self.bundle=None;self.memory.clear()
        else:remaining.pop(j)
        self.rows=self._read()
        require(self.p.step_count==before.step_count+1 and self.rows==remaining and tuple(expect)==w[:112] and events.deck(w)==deck,
                'Wrong Ceramic Fish card or Sozu potion outcome')
        self.active=True;self._publish();return self.view


class LooterMixin:
    def _capture(self,source):
        v=source.state.vector
        before=self._prior
        seen=getattr(self,'_extended_looter',None)
        self._extended_looter=None
        r=super()._capture(source)
        if not self._ordinary_run:return r
        core=self._provider.backend._env
        if (r.page=='REWARD_UNVERIFIED' and self._reward is None and seen and ordinary.ended(before,source)
                and seen[:2]==(before.engine_steps,v[3])):
            w=old.thieves.r3.ordinary.observer().inspect(core)
            if (w['steps']==source.engine_steps and w['physical_order']==[0] and not w['in_battle'] and not w['alive']
                    and not w['queue'] and not w['card_queue'] and len(w['rows'])==1):
                m=w['rows'][0]
                if m['id']=='LOOTER' and not m['hp'] and not any(m[k] for k in ('targetable','escaping','half_dead','will_escape')):
                    try:self._reward=LooterLoot(self._provider,self._delegate,seen[2])
                    except Unsupported:return r
                    return super()._capture(source)
        if (v[6:10]==(9,1,5,0) and v[993]==old.LOOTER and v[994]>0 and v[997:1000]==(0,0,1)
                and not any(v[1045:1253]) and ordinary.inventory(v)):
            purse=old.observer().values(core,source.engine_steps,(old.LOOTER,0,0,0,0))[0]
            if purse>0:self._extended_looter=(source.engine_steps,v[3],purse)
        return r
