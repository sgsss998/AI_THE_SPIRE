"""Test every newly exposed physical command, then replay the original policy twice to its next endpoint."""
import json,os,traceback
from hashlib import sha256
from .baseline import HERE,campaign,cohort,inputs
from . import edition,session
from ..following_combat.capture import replay,step
from ..rescore import score
from ..v77 import campaign as runner
from ...episode import state_bytes
from ...wall.verify import legal
from ..death_causes.blast import counter

def branches(i):
    source=campaign.read(cohort.HERE/'cases'/f'{i}.json')
    e,s,f=replay(edition,source['job'],source['prefix']);raw=e._raw;rights=legal(f)
    physical={b.policy_id:b.simulator_id for b in raw.bindings}
    assert not f.action_gaps and f.policy_mask==f.supported_actions and set(rights)==set(physical) and set(physical.values())=={j for j,b in enumerate(raw.backend_mask) if b}
    dead={j for j,m in enumerate(source['last_after']['rows']['rows']) if not m['targetable']}
    got=[];checks=campaign.read(HERE/'diagnostics'/f'{i}.json')['hits']
    for h in checks:assert h['same'] and f.state.vector[993+52*h['slot']+session.STRENGTH]==h['strength']
    for a in rights:
        rd,wr=os.pipe();pid=os.fork()
        if not pid:
            os.close(rd)
            try:
                pair=next(b for b in raw.bindings if b.policy_id==a);b=physical[a]
                trial=e._source._env.clone();assert trial.is_valid(b) and trial.step(b)
                result=step(s,f,a);env=e._source._env
                assert tuple(trial.observe())==e._raw.raw_base and counter().same_streams(env,trial)
                info=pair.description if hasattr(pair,'description') else pair.operation
                target=(a-10)//10 if 10<=a<60 else (a-75)//5 if 75<=a<100 else None
                if target is not None:assert target not in dead
                output=dict(a=a,physical=b,bind=str(info),target=target,physical_sha256=sha256(state_bytes(e._raw.raw_base)).hexdigest(),next_actions=legal(result),gaps=result.action_gaps)
            except BaseException:output={'error':traceback.format_exc()}
            with os.fdopen(wr,'w') as out:json.dump(output,out)
            os._exit(0)
        os.close(wr)
        with os.fdopen(rd) as reader:result=json.load(reader)
        _,status=os.waitpid(pid,0);assert not status and 'error' not in result,(i,a,result)
        got.append(result)
    campaign.write(HERE/'branches'/f'{i}.json',dict(index=i,seed=source['seed'],dead=sorted(dead),rows=got,signature=edition.interface_signature().state_sha256))
    print('branches',i,len(got),flush=True)

def route(i):
    r=campaign.read(cohort.HERE/'cases'/f'{i}.json');_,text=runner.worker(r['job'],edition.__name__,2000);record=json.loads(text);result=score(record)
    assert result['repeat']
    prefix=record['actions'][:len(r['prefix'])]==r['prefix']
    out=dict(i=i,job=r['job'],old_prefix=prefix,signature=edition.interface_signature().state_sha256,
             after=result,inputs=record['actions'],old_steps=len(r['prefix']))
    campaign.write(HERE/'routes'/f'{i}.json',out)
    print('route',i,prefix,result['reason'],result['floor'],result['cause'],flush=True)

def run():
    for kind,fun in [('branches',branches),('routes',route)]:
        (HERE/kind).mkdir(exist_ok=True)
        for entry in inputs():
            try:fun(entry['index'])
            except Exception:print('ERROR',kind,entry['index'],traceback.format_exc(),flush=True)
if __name__=='__main__':run()
