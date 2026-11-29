"""Bind surviving masked bandits to their unchanged original encounter positions."""
from dataclasses import replace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...death_family import session as battle
from ..retail_combat.retained_split import decision_pages

ROSTER=('POINTY','ROMEO','BEAR')
PHYSICAL=tuple(battle.MONSTERS[name]+1 for name in ROSTER)
split=bind(battle.casualties,COMPANIONS=set(ROSTER),VICTIMS=set(ROSTER),RESIDUAL={'POISON','WEAK','VULNERABLE','STRENGTH'})

def actual(frame,e):
    if frame is None or frame.done or frame.page!='DELEGATED':return None
    v=frame.state.vector
    if v[4:8]!=(2,20,9,1) or tuple(v[i] for i in (993,1045,1097,1149,1201))!=(*PHYSICAL,0,0):return None
    r=e._raw;env=e._source._env
    if r is None or r is not e._source._current or r.engine_steps!=env.steps or frame.engine_steps!=env.steps or v[993:1253]!=r.raw_base[993:1253]:return None
    w=battle.r3.ordinary.observer().inspect(env)
    if (tuple(x['id'] for x in w['rows'])!=ROSTER or w['input']!=1 or w['queue'] or
            r.hand_order.active or w['physical_order']!=[0,1,2]):return None
    found=split(frame,w)
    if found is None or not found[0] or found[1]:return None
    dead=set(found[0])
    if not battle.checked_bindings(frame,r,env,dead,False):return None
    return dead
def attach(owner):
    pages=decision_pages(owner);lower=pages._publish;e=pages._backing
    def publish(f):
        before=pages._source
        out=lower(f)
        if (out.action_gaps!=('death_boundary_unknown',) or any(out.supported_actions) or before is None or before.done
                or before.state.vector[3:10]!=f.state.vector[3:10] or f.action_gaps or f.policy_mask is None or f.policy_mask!=f.supported_actions):
            return out
        dead=actual(f,e)
        if not dead:return out
        v=list(out.state.vector)
        for i in dead:
            k=993+52*i
            v[k+10:k+52]=[0]*42
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(v)),supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
