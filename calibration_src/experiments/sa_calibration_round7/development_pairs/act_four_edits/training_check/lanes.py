"""Exercise concurrent vector lanes, terminal copies, seed rollover and step caps independently."""
from pathlib import Path
import json
import numpy as np
from . import audit,build
from .. import paired

FIXTURES=(('shield-left',0),('shield-right-pass',2),('shield-pass',3),('heart-35-fixes',5),('heart-1014-fixes',5),('heart-fragile',0),('victory-35',12))
def fixture(name,index):
    e,s,f,r=audit.baseline(name)
    for row in r['rows'][:index]:f=paired.sim.step(s,f,paired.action(row['command']))
    g=r['conditions'];action=paired.action(r['rows'][index]['command'])
    seq=audit.physical(e,f)[action];assert len(seq)==1
    original=e._source._env.clone();f=paired.sim.step(s,f,action)
    return dict(case=name,index=index,raw=seq[0],core=original,seed=g['seed'],after=audit.root_truth(e,f),mask=np.array(e._source._env.mask()),over=f.done,win=e._source._env.won)

def batch_trial(mod,states,threads):
    n=len(states);v=mod.Batch(n,threads=threads);v.reset([x['seed'] for x in states])
    for j,x in enumerate(states):v._fixture(j,x['core'])
    assert v.step(np.array([x['raw'] for x in states],dtype=np.int32))==0
    report=[]
    for j,x in enumerate(states):
        done=x['over'];truth=x['after']
        assert bool(v.terminated[j])==done and not bool(v.truncated[j]) and bool(v.won[j])==x['win']
        assert np.array_equal(audit.terminal_obs(v,j,done),truth)
        if done:
            assert int(v.seed[j])==x['seed']+n and not np.array_equal(v.obs[j],v.final_obs[j])
            assert not v._state(j,False).done and v._state(j,True).done
        else:assert np.array_equal(v.mask[j],x['mask'])
        report.append(dict(case=x['case'],original_step=x['index'],slot=j,terminal=done,win=x['win'],physical_state_sha=__import__('hashlib').sha256(truth.tobytes()).hexdigest(),seed_after=int(v.seed[j])))
    episodes=v.pop_episodes();assert sorted(int(ep['slot']) for ep in episodes)==[j for j,x in enumerate(states) if x['over']]
    assert not v.pop_episodes()
    return report
def controls(mod,states):
    x=states[0];v=mod.Batch(1,max_steps=x['core'].steps+1);v.reset([x['seed']]);v._fixture(0,x['core'])
    before=v.obs.copy();seed=v.seed.copy();assert v.step(np.array([146],dtype=np.int32))==1 and np.array_equal(v.obs,before) and np.array_equal(v.seed,seed)
    assert not v.terminated[0] and not v.truncated[0] and not v.pop_episodes()
    try:v._state(0,True)
    except ValueError:pass
    else:raise AssertionError('An empty finished lane was exposed')
    assert v.step(np.array([x['raw']],dtype=np.int32))==0 and v.truncated[0] and not v.terminated[0]
    assert np.array_equal(v.final_obs[0],x['after']) and not v.won[0] and v.pop_episodes()[0]['truncated']
    terminal=next(q for q in states if q['over'] and q['win']);v=mod.Batch(1,max_steps=terminal['core'].steps+1);v.reset([terminal['seed']]);v._fixture(0,terminal['core'])
    assert not v.step(np.array([terminal['raw']],dtype=np.int32)) and v.terminated[0] and v.won[0] and not v.truncated[0]
    return ['invalid-action-no-state-change','empty-finished-record-rejected','step-cap-kept-distinct','victory-on-step-cap-remains-victory']
def run(folder):
    folder=Path(folder);info=json.loads((folder/'BUILD.json').read_bytes());mod=build.open_build(folder)
    assert bool(mod.openmp)==info['openmp'];states=[fixture(*pair) for pair in FIXTURES]
    report=[]
    for order in (states,list(reversed(states))):
        for threads in ((1,2) if mod.openmp else (1,)):
            report.append(dict(threads=threads,lanes=batch_trial(mod,order,threads)))
    paired.campaign.write(audit.HERE/('OPENMP.json' if mod.openmp else 'SERIAL.json'),dict(signature=info['signature'],openmp=bool(mod.openmp),runs=report,controls=controls(mod,states)))
if __name__=='__main__':
    import sys
    run(sys.argv[1])
