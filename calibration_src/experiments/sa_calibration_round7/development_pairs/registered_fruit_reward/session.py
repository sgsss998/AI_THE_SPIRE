"""Expose the actual bottled Fruit Juice on an otherwise exhausted combat reward screen."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Frame,require
from ...special_loot.session import SpecialLoot
from ...shop_range.session import FRUIT,relic_id,relics
from ...ordinary_pairs.reward_inventory.session import GAPS

PARTY=frozenset(relic_id(k) for k in ('RUNIC_DOME','CENTENNIAL_PUZZLE','CALLING_BELL','THE_BOOT','PEAR','TURNIP','SINGING_BOWL'))
END=[(6,0,0,0,0,1)]


def slot(v):
    if (v[4:10]!=(2,20,2,0,5,0) or v[16]!=2 or v[23]!=len(PARTY) or frozenset(dict(relics(v)))!=PARTY
            or sorted(v[17:19])!=[0,FRUIT] or any(v[19:22])):return None
    return v[17:19].index(FRUIT)


def settled(before,after,i):
    if slot(before)!=i:return False
    wanted=list(before);wanted[0]+=5;wanted[1]+=5;wanted[17+i]=0
    return tuple(wanted)==tuple(after)


class StandaloneFruit(SpecialLoot):
    def _publish(self):
        super()._publish()
        i=slot(self.p.base)
        if i is None or self.bundle is not None or self.rows!=END or self.provider.peek()!=self.p:return
        a,wire=70+i,50+5*i;env=self.provider.backend._env
        if (self._actions!={105+i:('discard',75+i),171:('proceed',81)} or
                (a,wire) not in {(b.policy_id,b.simulator_id) for b in self.core._current.action_bindings}
                or not self.p.mask146[wire] or not env.is_valid(wire) or tuple(env.observe())!=self.p.base):return
        test=env.clone()
        if not test.step(wire) or not settled(self.p.base,test.observe(),i):return
        self._actions[a]=('fruit',wire);self.choices[a]=('fruit',i)
        state=self.view.policy
        self.view=Frame(self.token,replace(state,mask189=tuple(j in self._actions for j in range(189)),
                        unknown_actions=tuple(j for j in state.unknown_actions if j!=a)))

    def step(self,a,*,token):
        if self.choices.get(a,(None,None))[0]!='fruit':return super().step(a,token=token)
        require(self.active and token==self.token and self.p==self.provider.peek() and self.bundle is None and self.rows==END,
                'Expired or different Fruit Juice decision')
        before=self.p;i=self.choices[a][1];core=self.core._current
        self.active=False
        self.core.step(a,frame_id=core.frame_id,action_version=core.action_version)
        self.p=self.provider.peek()
        require(self.p.step_count==before.step_count+1 and settled(before.base,self.p.base,i) and self._read()==END,
                'Fruit Juice did not settle exactly once on the same empty reward')
        self.active=True;self._publish()
        return self.frame()


def install(engine):
    if getattr(engine,'_fruit_on_exhausted_ordinary_bowl',False):return engine
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        f=old(source);h=owner._reward
        if (f.page!='COMBAT_REWARD' or type(h) is not SpecialLoot or not h.active or h.bundle is not None or
                h.rows!=END or slot(h.p.base) is None or h.p!=h.provider.peek() or source.engine_steps!=h.p.step_count):return f
        lifted=object.__new__(StandaloneFruit);lifted.__dict__.update(vars(h));lifted._publish()
        if not any(op=='fruit' for op,_ in lifted._actions.values()):return f
        owner._reward=lifted
        return old(source)
    owner._capture=capture;engine._fruit_on_exhausted_ordinary_bowl=True
    return engine


def project(f,e):
    h=e._inner.delegate._reward
    if (type(h) is not StandaloneFruit or f.page!='COMBAT_REWARD' or not h.active or h.rows!=END or h._read()!=END or
            h.p!=h.provider.peek() or h.p.step_count!=f.engine_steps or h.frame().policy.unknown_actions or set(f.action_gaps)-GAPS):return f
    i=slot(f.state.vector);rights={171}
    if i is not None:rights.update((70+i,105+i))
    elif any(f.state.vector[17:22]):return f
    if set(h._actions)!=rights or {j for j,z in enumerate(f.supported_actions) if z}!=rights:return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
