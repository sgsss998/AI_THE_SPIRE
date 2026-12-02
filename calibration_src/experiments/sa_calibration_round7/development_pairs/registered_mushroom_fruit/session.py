"""Drink Fruit Juice on the original mushroom ambush page and preserve its effect on combat entry."""
from dataclasses import replace
from numbers import Integral
from ...combat_rewards.ambush import Ambush
from ...shop_range.session import FRUIT
from experiments.reward_mask_parity193.session import OUTSIDE
from ..registered_dagger_roster.session import find_layer
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind

locate=bind(find_layer,Signed=Ambush)

def physical_effect(before,after,slot):
    delta=after[1]-before[1]
    if delta not in (5,10) or before[17+slot]!=FRUIT:return False
    expected=list(before)
    for n in (0,1,898,899):expected[n]+=delta
    expected[17+slot]=0
    return tuple(expected)==tuple(after)

def install_engine(e):return e
def install(owner):
    from ..following_combat.session import decision_pages
    node=locate(owner);back=decision_pages(owner)._backing;show=node._show;advance=node.step
    def can_use(slot):
        b=node.battle
        if b is None or b.page!='DELEGATED' or not b.supported_actions[70+slot]:return False
        raw=back._raw;env=back._source._env;wire=50+5*slot
        if (raw is not back._source._current or b.engine_steps!=env.steps or b.state.vector[17+slot]!=FRUIT
            or not env.is_valid(wire) or not any((x.policy_id,x.simulator_id,x.operation)==(70+slot,wire,'fixed') for x in raw.bindings)):
            return False
        before=tuple(env.observe());t=env.clone()
        return t.step(wire) and physical_effect(before,t.observe(),slot)
    def publish(values):
        f=show(values);v=f.state.vector
        slots=[i for i in range(int(v[16])) if v[17+i]==FRUIT and can_use(i)]
        if not slots:return f
        mask=list(f.supported_actions)
        for i in slots:mask[70+i]=True
        mask=tuple(mask)
        complete=all(not v[17+i] or (mask[105+i] and (v[17+i] not in OUTSIDE or i in slots)) for i in range(int(v[16])))
        node.current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,
                             action_gaps=() if complete else f.action_gaps)
        return node.current
    def step(action,*,frame_id,action_version):
        with node._lock:
            f=node.current;b=node.battle
            if (b is None or f is None or f.frame_id!=frame_id or f.action_version!=action_version or
                not isinstance(action,Integral) or isinstance(action,bool) or not 70<=action<75 or not f.supported_actions[action]):
                return advance(action,frame_id=frame_id,action_version=action_version)
            slot=action-70
            if not can_use(slot):raise RuntimeError('Fruit Juice physical action changed on the ambush page')
            result=node.owner.step(action,frame_id=b.frame_id,action_version=action_version)
            if result.engine_steps!=b.engine_steps+1 or not physical_effect(b.state.vector,result.state.vector,slot):
                raise RuntimeError('Original-confirmation Fruit Juice changed an unrelated combat field')
            values=list(f.state.vector);values[:2]=result.state.vector[:2];values[17+slot]=0
            node.battle=result
            return node._show(values)
    node._show=publish;node.step=step
    return owner
