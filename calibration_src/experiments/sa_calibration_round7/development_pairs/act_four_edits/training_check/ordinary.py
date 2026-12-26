"""Compare complete native observations and masks outside the two changed fourth-act fights."""
import numpy as np
from . import build,audit
from .. import paired
def run(current,old):
    new=build.open_build(current).Batch(2);old=build.open_build(old).Batch(2)
    seeds=[601939345407460921,7311000000000000021]
    for batch in (new,old):batch.reset(seeds)
    peak=[0,0];completed=[0,0]
    for step in range(160):
        assert np.array_equal(new.obs,old.obs) and np.array_equal(new.mask,old.mask)
        actions=[]
        for j,mask in enumerate(new.mask):
            state=new.obs[j];assert state[4] in (1,2,3)
            peak[j]=max(peak[j],int(state[3]));options=np.flatnonzero(mask)
            cards=[int(x) for x in options if x<50]
            if cards:choice=cards[(step+j)%len(cards)]
            elif 80 in options:choice=80
            else:choice=int(options[0])
            actions.append(choice)
        for batch in (new,old):assert batch.step(np.asarray(actions,dtype=np.int32))==0
        for name in ('won','terminated','truncated','seed','obs','mask'):
            assert np.array_equal(getattr(new,name),getattr(old,name)),(step,name)
        for j,done in enumerate(new.terminated):
            if done:completed[j]+=1;assert np.array_equal(new.final_obs[j],old.final_obs[j])
    paired.campaign.write(audit.HERE/'ORDINARY.json',dict(seeds=seeds,steps_per_lane=160,lanes=2,highest_floor=peak,completed=completed,identical=True,native_state_width=1761,native_action_width=146))
if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
