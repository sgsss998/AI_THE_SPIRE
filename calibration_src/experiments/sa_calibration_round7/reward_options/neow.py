"""Support original Neow reward clicks with a full belt and repeated use of a physical potion slot."""
from dataclasses import replace
from numbers import Integral
from uuid import uuid4
from experiments.reward_frontier193 import session as native
from experiments.policy_neow_cards.session import require
from silent_env.runtime import StaleFrameError
from ..shop_range import session as pot
from ..shop_range.followup import effects

def controller(session):
    seen=set();nodes=[session]
    while nodes:
        node=nodes.pop()
        if id(node) in seen:continue
        seen.add(id(node))
        if isinstance(node,native.CompactPolicySession):return node
        parts=vars(node)
        nodes.extend(parts[k] for k in ('delegate','owner','base','pages','_parent','_owner') if parts.get(k) is not None)
    raise ValueError('Neow reward owner missing')

def install(session):
    n=controller(session);original=n.step;old_render=n._render
    def render(under,pouch,expected=None):
        raw=n.delegate._source._current;v=raw.raw_base
        if expected!=():
            f=old_render(under,pouch,expected)
        else:
            require(under is n.delegate._current and raw is n.delegate._raw and raw.engine_steps==under.engine_steps
                    and under.page=='REWARD_UNVERIFIED' and raw.choice_metadata['packet_sha256']==raw.packet_sha256
                    and tuple(raw.raw_base[322:706])==(6,0,0,0,0,1)+(0,)*378 and len(raw.choice_metadata['choices'])==1
                    and raw.choice_metadata['choices'][0]['kind_name']=='SKIP' and raw.backend_mask[81],'Wrong emptied Neow shelf')
            native.invariant(n._opening.state.vector,v,2)
            cells=list(n._opening.state.vector);cells[:322]=v[:322];cells[322:706]=[0]*384;cells[1769]=0
            cells[2683:2748]=[2]+[0]*64;cells[2968:3114]=[1]+[0]*145
            f=native.version(replace(under,frame_id=str(uuid4()),page=native.PAGE,state=replace(under.state,vector=tuple(cells))))
            n._bound,n._raw,n._targets=under,raw,()
        actions={171,*range(110,110+len(n._targets))};complete=True
        binds={(b.policy_id,b.simulator_id) for b in raw.bindings}
        for j,item in enumerate(pouch):
            if not item:continue
            if (105+j,75+j) in binds and raw.backend_mask[75+j]:actions.add(105+j)
            else:complete=False
            if item not in pot.OUTSIDE:continue
            eid=50+5*j
            if (70+j,eid) not in binds or not raw.backend_mask[eid]:complete=False;continue
            trial=n.delegate._source._env.clone();start=effects.reader().streams(trial)[0] if item==effects.BREW else None
            if trial.step(eid) and (effects.check_brew(v,tuple(trial.observe()),j,start,effects.reader().streams(trial)[0])
                                    if item==effects.BREW else pot.drank(v,tuple(trial.observe()),j)):
                actions.add(70+j)
            else:complete=False
        mask=tuple(i in actions for i in range(193))
        n._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,
                           action_gaps=() if complete else ('unverified_neow_potion_effect',));return n._current
    n._render=render
    def request(a,*,frame_id,action_version):
        with n._lock,n.delegate._lock:
            f=n._current
            if (f is None or f.page!=native.PAGE or isinstance(a,bool) or not isinstance(a,Integral) or
                    not 0<=a<len(f.supported_actions) or not f.supported_actions[a]):
                return original(a,frame_id=frame_id,action_version=action_version)
            if f.frame_id!=frame_id or n._bound is not n.delegate._current:raise StaleFrameError('Expired opening potion offer')
            require(action_version==native.POLICY_VERSION,'Invalid Neow potion action version')
            v=f.state.vector;pouch=v[17:19]
            if 110<=a<110+len(n._targets) and not 0 in pouch:
                n._current=replace(f,frame_id=str(uuid4()));return n._current
            if a==171 and not n._targets:
                raw=n._raw;require(raw is n.delegate._raw and raw.backend_mask[81] and raw.raw_base[322:328]==(6,0,0,0,0,1),'Neow leave changed')
                opening=n._opening;legacy=n.delegate._legacy;low=legacy._dispatch_reward(81)
                under=n.delegate._sync(legacy._cost_projection(legacy._version(low)),None)
                require(under.state.vector[6]==5 and under.state.vector[17:19]==pouch and under.engine_steps==raw.engine_steps+1,'Lost emptied Neow room')
                native.invariant(opening.state.vector,under.state.vector,5)
                return n._passthrough(under)
            if a not in (70,71,105,106):
                return original(a,frame_id=frame_id,action_version=action_version)
            j=a-(70 if a<105 else 105);eid=50+5*j if a<105 else 75+j
            legacy=n.delegate._legacy;inner=legacy._delegate;collector=inner.delegate;src=inner._core._session
            old=src._current
            require(old is n._raw and legacy._source is inner._current and inner._parent is collector._current and
                    collector._source_id==old.frame_id and old.engine_steps==f.engine_steps,'Neow potion lost its source')
            target=n._targets;core=inner._core._current
            initial=effects.reader().streams(src._env)[0] if pouch[j]==effects.BREW and a<105 else None
            current=inner._core.step(a,frame_id=core.frame_id,action_version=core.action_version)
            nw=src._current;w=nw.raw_base
            if a>=105:
                exp=list(old.raw_base);exp[17+j]=0;exp[322:706]=w[322:706];require(tuple(exp)==w,'Wrong bottle discarded')
            elif pouch[j]==effects.BREW:require(effects.check_brew(old.raw_base,w,j,initial,effects.reader().streams(src._env)[0]),'Wrong Neow potion refill')
            else:require(pot.drank(old.raw_base,w,j),'Wrong Neow potion consumption')
            require(nw.engine_steps==old.engine_steps+1 and all(w[i:i+5]==old.raw_base[i:i+5] for i in range(322,706,6)),'Potion changed opening rewards')
            collector._transition=(old,eid,None)
            try:parent=collector._capture(current)
            finally:collector._transition=None
            low=legacy._publish(inner._sync(parent));under=n.delegate._sync(legacy._cost_projection(legacy._version(low)),None)
            opening=n._opening.state;sup=list(opening.vector);sup[:3]=w[:3]
            n._opening=replace(n._opening,state=replace(opening,vector=tuple(sup)))
            return render(under,w[17:19],target)
    n.step=request
    return session
