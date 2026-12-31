import json,gzip
from pathlib import Path
from experiments.sa_calibration_round6.reference import write,sha
from ...death_family.verify import to,step
from ...wall.verify import legal
from . import candidate,session
HERE=Path(__file__).resolve().parent

def cases():
    out=[]
    for file in sorted((HERE.parents[1]/'runs/discovery-300-v14').glob('shard-*.jsonl.gz')):
        for r in map(json.loads,gzip.open(file,'rt')):
            if r['reason']!='unsupported':continue
            a=r['actions'][-1];v=dict(r['stop']['before']['state_nonzero']);w=dict(r['stop']['after']['state_nonzero'])
            if 70<=a<75 and v.get(17+a-70)==session.POTION and w.get(26)==12 and w.get(27)==1:
                out.append((file,r))
    return out

def branch(r,i):
    e,s,f=to(candidate,r['seed'],r['actions'])
    assert f.page==session.PAGE,(r['seed'],f.page,legal(f))
    h,p=session.objects(e._source._env);n=len(p)
    assert legal(f)==list(range(110,110+n))
    follow=step(s,f,110+i);actual,rest=session.objects(e._source._env)
    assert follow.engine_steps==f.engine_steps+1 and tuple(c[1] for c in rest)==tuple(c[1] for j,c in enumerate(p) if i!=j)
    assert actual[-1][1]==p[i][1] and actual[:-1]==h and actual[-1][4]==min(p[i][4],0)
    return dict(index=i,source=p[i],arrived=actual[-1],discard_before=[x[1] for x in p],discard_after=[x[1] for x in rest],next_page=follow.page,next_actions=legal(follow))

def main():
    out=[]
    for file,r in cases():
        trials=[]
        for i in range(int(dict(r['stop']['after']['state_nonzero'])[1766])):trials.append(branch(r,i))
        out.append(dict(seed=r['seed'],source=sha(file),trials=trials))
    write(HERE/'RESULT.json',dict(signature=candidate.interface_signature().state_sha256,native=sha(HERE.parent/'ORIGINAL.json'),cases=out))
    print(len(out),sum(len(x['trials']) for x in out))
if __name__=='__main__':main()
