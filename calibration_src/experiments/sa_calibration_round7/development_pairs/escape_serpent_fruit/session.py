"""Keep a physical Fruit Juice available on a proven empty-escape reward or either deferred serpent page."""
from dataclasses import replace
from numbers import Integral
from experiments.reward_ui_adapter.adapter import Frame, require
from experiments.sa_calibration_round4.events.serpent import CONTINUE,LEAVE
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ...event_inventory.serpent import EventBelt
from ...shop_range.session import FRUIT,relics,relic_id
from ...special_loot.smoke import EmptySmokeLoot

PARTY={(relic_id('RING_OF_THE_SNAKE'),0),(relic_id('CAULDRON'),0)}
REWARD_GAPS={'native_reward_legal_oracle_partial','inventory_or_claim_actions_unverified'}


def slot(v):
    belt=v[17:22]
    if v[16]!=2 or sorted(belt[:2])!=[0,FRUIT] or any(belt[2:]) or set(relics(v))!=PARTY:return None
    return belt.index(FRUIT)


def settled(v,w,i,drink):
    if slot(v)!=i:return False
    expected=list(v);expected[17+i]=0
    if drink:
        expected[0]+=5;expected[1]+=5
    return tuple(expected)==tuple(w)


def bindings(frame):
    return {(b.policy_id,b.simulator_id) for b in frame.action_bindings}


def bottle_works(engine,v,i,drink):
    env=engine._source._env
    eid=50+5*i if drink else 75+i
    if tuple(env.observe())!=tuple(v) or not env.is_valid(eid):return False
    copy=env.clone()
    return bool(copy.step(eid) and settled(v,copy.observe(),i,drink))


class EmptyFruit(EmptySmokeLoot):
    def _publish(self):
        super()._publish()
        i=slot(self.p.base)
        if i is None or self.rows!=[(6,0,0,0,0,1)]:return
        aid,eid=70+i,50+5*i
        env=self.provider.backend._env
        if ((aid,eid) not in bindings(self.core._current) or not self.p.mask146[eid] or not env.is_valid(eid)
                or 105+i not in self._actions):return
        trial=env.clone()
        if not trial.step(eid) or not settled(self.p.base,trial.observe(),i,True):return
        self._actions[aid]=('fruit',eid);self.choices[aid]=('fruit',i)
        view=self.view.policy
        self.view=Frame(self.token,replace(view,mask189=tuple(j in self._actions for j in range(189)),
                                   unknown_actions=tuple(j for j in view.unknown_actions if j!=aid)))

    def step(self,aid,*,token):
        if self.choices.get(aid,(None,))[0]!='fruit':return super().step(aid,token=token)
        require(self.active and self.p==self.provider.peek() and self.token==token,'Expired empty reward')
        before=self.p;i=self.choices[aid][1];f=self.core._current
        self.active=False
        self.core.step(aid,frame_id=f.frame_id,action_version=f.action_version)
        self.p=self.provider.peek()
        require(self.p.step_count==before.step_count+1 and settled(before.base,self.p.base,i,True)
                and self._read()==self.rows,'Drinking on the empty reward changed the room or inventory')
        self.active=True;self._publish()
        return self.frame()


class SerpentFruit(EventBelt):
    def _event_page(self,page):
        f=super()._event_page(page);v=f.state.vector;i=slot(v);core=self._underlying
        if (i is None or page not in (CONTINUE,LEAVE) or core.page!='DELEGATED' or
                core.state.vector[6]!=(1 if page==CONTINUE else 5) or v[2969]!=(1 if page==CONTINUE else 2)):return f
        raw=self.engine._raw
        if (raw is not self.engine._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[17:22]!=v[17:22]
                or any(not core.supported_actions[a] or (a,eid) not in {(b.policy_id,b.simulator_id) for b in raw.bindings} or not raw.backend_mask[eid]
                       or not bottle_works(self.engine,raw.raw_base,i,drink)
                       for a,eid,drink in ((70+i,50+5*i,True),(105+i,75+i,False)))):return f
        mask=tuple(j in (70+i,105+i,110) for j in range(len(f.supported_actions)))
        self._visible=replace(f,supported_actions=mask,policy_mask=mask,action_gaps=())
        return self._visible

    def step(self,action,*,frame_id,action_version):
        with self._lock:
            f=self._visible
            i=slot(f.state.vector) if f is not None and f.page in (CONTINUE,LEAVE) else None
            if (i is None or isinstance(action,bool) or not isinstance(action,Integral)
                    or action not in (70+i,105+i) or not f.supported_actions[action]):
                return super().step(action,frame_id=frame_id,action_version=action_version)
            if f.frame_id!=frame_id:raise StaleFrameError('Serpent bottle menu changed')
            if f.action_version!=action_version:raise InterfaceMismatch('Wrong serpent action version')
            before=self.engine._raw;self._submit(action);after=self.engine._raw
            if after.engine_steps!=before.engine_steps+1 or not settled(before.raw_base,after.raw_base,i,action==70+i):
                raise InterfaceMismatch('Drinking or dropping altered the pending serpent settlement')
            return self._event_page(f.page)


def attach(engine,owner):
    node=owner
    while node is not None and type(node) is not EventBelt:
        node=next((vars(node)[k] for k in ('delegate','base','owner') if k in vars(node)),None)
    if node is None or node._visible is not None:raise InterfaceMismatch('Expected unused serpent inventory adapter')
    node.__class__=SerpentFruit
    stack=engine._inner.delegate;old_capture=stack._capture
    def capture(source):
        frame=old_capture(source);holder=stack._reward
        if frame.page=='COMBAT_REWARD' and type(holder) is EmptySmokeLoot and slot(source.state.vector) is not None:
            holder.__class__=EmptyFruit;holder._publish()
            return old_capture(source)
        return frame
    stack._capture=capture
    return owner


def project(engine,f):
    d=engine._inner.delegate._reward
    if f.page!='COMBAT_REWARD' or type(d) is not EmptyFruit or d.p!=d.provider.peek() or d.p.step_count!=f.engine_steps:return f
    i=slot(f.state.vector)
    if i is None:
        if any(f.state.vector[17:22]):return f
        menu={171}
    else:menu={171,70+i,105+i}
    if (d.rows!=[(6,0,0,0,0,1)] or menu!=set(d._actions) or d.view.policy.unknown_actions
            or menu!={i for i,b in enumerate(f.supported_actions) if b} or set(f.action_gaps)-REWARD_GAPS):return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
