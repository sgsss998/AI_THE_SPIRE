from ..registered_round20_effects import candidate as base
from ..registered_round20_effects.real import HERE as POWER
from ..registered_looter_terminal.audit import read_packed
from ..following_combat.capture import step
from ...combat_rewards.ambush import Ambush
from pathlib import Path
HERE=Path(__file__).resolve().parent

def target(s):
    seen=set();nodes=[s]
    while nodes:
        n=nodes.pop()
        if id(n) in seen:continue
        seen.add(id(n))
        if isinstance(n,Ambush):return n
        nodes.extend(x for k,x in vars(n).items() if k in ('owner','base','delegate','session','inner','parent','source',
            'wrapped','_owner','_base','_session','_parent') and hasattr(x,'__dict__'))
    raise ValueError('Missing original Mushrooms confirmation owner')

def before(module):
    old=read_packed(POWER/'originals/20.json.gz');e=module.make_engine();s=module.make_session(e);f=s.reset(old['seed'])
    for row in old['rows'][:97]:
        if row['public_action'] is not None:f=step(s,f,row['public_action'])
    assert f.page=='MUSHROOMS_FIGHT_CONFIRM'
    return e,s,f

def run():
    e,s,f=before(base);amb=target(s)
    b=amb.battle;print(type(amb),f.state.vector[:24],b.state.vector[:24],e._raw.page if hasattr(e._raw,'page') else '',flush=True)
    print(f.action_gaps,[(k,b.supported_actions[k]) for k in (70,105,110)],flush=True)
    raw=e._raw;print([(r.policy_id,r.simulator_id,r.operation) for r in raw.bindings if r.policy_id in (70,105)],flush=True)
    old=tuple(e._source._env.observe());trial=e._source._env.clone()
    gate=[r.simulator_id for r in raw.bindings if r.policy_id==70];print(gate,trial.is_valid(gate[0]),trial.step(gate[0]),flush=True)
    print('raw',[(j,a,bb) for j,(a,bb) in enumerate(zip(old,trial.observe())) if a!=bb],flush=True)
    new=step(amb.owner,b,70)
    print('public',[(j,a,bb) for j,(a,bb) in enumerate(zip(b.state.vector,new.state.vector)) if a!=bb],flush=True)
if __name__=='__main__':run()
