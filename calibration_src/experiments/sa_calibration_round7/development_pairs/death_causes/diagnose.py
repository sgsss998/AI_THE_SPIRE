from . import cohort,blast
from ..following_combat.capture import replay,step
def inspect(i):
    r=cohort.campaign.read(cohort.HERE/'cases'/f'{i}.json');e,s,f=replay(cohort.version,r['job'],r['prefix'][:-1]);env=e._source._env
    old=tuple(env.observe());a=r['last_action'];binding=next(b for b in e._raw.bindings if b.policy_id==a);move=binding.simulator_id
    control=env.clone();v=next(h['slot'] for h in r['physical_history'] if h['step']==r['steps'] and h['old_row'][blast.CE]);n=int(old[993+52*v+blast.CE])
    blast.counter().without_blast(env,control,v,n);assert control.step(move)
    f=step(s,f,a);w=tuple(control.observe());actual=tuple(env.observe());delta=[(j,o,x) for j,(o,x) in enumerate(zip(w,actual)) if o!=x];proj=[(j,o,x) for j,(o,x) in enumerate(zip(actual,f.state.vector)) if o!=x]
    print(i,'diff',delta[:20], 'proj',proj[:25], 'input',e._raw.choice_metadata['selection']['task_name'],flush=True)
    return delta
if __name__=='__main__':
    import sys
    for i in sys.argv[1:]:inspect(int(i))
