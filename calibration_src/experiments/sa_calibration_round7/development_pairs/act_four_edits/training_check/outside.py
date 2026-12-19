"""Use a real ordinary-start A20 third-act boss as a negative control for the fourth-act-only changes."""
import numpy as np
from pathlib import Path
from . import build,audit
from .. import paired
from ..rebirth import edition
def run(left,right):
    newer,older=map(build.open_build,(left,right));prefix=paired.campaign.read(paired.HERE/'other-ordinary.json');end=paired.campaign.read(paired.HERE/'other-first.json')
    seed=prefix['seed'];line=end['actions'];cut=len(prefix['actions']);assert line[:cut]==prefix['actions']
    e,s,f=paired.sim.at(edition,seed,prefix['actions'])
    cases=0;terminal=0
    for action in line[cut:]:
        core=e._source._env;assert f.state.vector[3:5]==(50,3) and f.supported_actions[action]
        options=np.flatnonzero(core.mask()).astype(np.int32)
        rows=[audit.make_batch(mod,[core]*len(options),seed) for mod in (newer,older)]
        for batch in rows:assert batch.step(options)==0
        a,b=rows
        for key in ('obs','mask','won','terminated','truncated','seed'):assert np.array_equal(getattr(a,key),getattr(b,key)),(cases,key)
        for j in np.flatnonzero(a.terminated):
            assert np.array_equal(a.final_obs[j],b.final_obs[j]);terminal+=1
        cases+=len(options);f=paired.sim.step(s,f,action)
    assert f.done and f.state.vector[0]==0
    paired.campaign.write(audit.HERE/'OUTSIDE_BOSS.json',dict(ordinary_seed=seed,public_opening_steps=cut,natural_terminal_step=len(line),
        physical_boss_decisions=len(line)-cut,all_counterfactual_raw_actions=cases,terminal_counterfactuals=terminal,unchanged=True))
if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
