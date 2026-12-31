"""Independently choose every physical card from each naturally reached smith screen."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import random
from experiments.sa_calibration_round6.reference import read,write
from experiments.wing_removal_640.session import current_deck
from ...episode import select,fingerprint
from ...grids.verify import step
from ..verify import keys,rejected
from . import sample,candidate

def branch(pair):
    row,j=pair;e,s,f=sample.to(row,candidate)
    original=current_deck(e); start=f; f=step(s,f,111)
    ids=f.state.vector[2684:2748];positions=[int(x)-203 for x in ids if x]
    drop=[105+i for i,k in enumerate(f.state.vector[17:22]) if k]
    def exact(result,options):
        assert not result.action_gaps and result.policy_mask==result.supported_actions and keys(result)==sorted(options)
    choices=[110+i for i in range(len(positions))]
    exact(f,[*choices,*drop,173]); assert rejected(s,f,172)
    if j==0:
        f=step(s,f,173);assert f.page=='DELEGATED' and f.state.vector[6]==7 and current_deck(e)==original
        f=step(s,f,111);exact(f,[*choices,*drop,173])
    if drop and j<=2:
        if j==0:
            f=step(s,f,drop[0]);f=step(s,f,173);assert not any(f.state.vector[17:22])
            f=step(s,f,111);drop=[]
    a=110+j;f=step(s,f,a);exact(f,[172,173,*drop])
    f=step(s,f,173);exact(f,[*choices,*drop,173]); f=step(s,f,a)
    if drop and j==1:f=step(s,f,drop[0]);drop=[]
    exact(f,[172,173,*drop]);post=step(s,f,172);exact(post,[171,*drop])
    if drop and j==2:post=step(s,post,drop[0]);drop=[]
    assert post.page=='PERMANENT_CARD_LEAVE' and start.state.vector[3114:3118]==post.state.vector[3114:3118]
    end=step(s,post,171);assert end.page=='DELEGATED' and end.state.vector[6]==5
    pos=positions[j];expected=list(original);cid,up,extra,bottle=expected[pos];expected[pos]=(cid,up+1,extra,bottle)
    assert current_deck(e)==tuple(expected) and end.state.vector[3114:3118]==start.state.vector[3114:3118]
    result=dict(seed=row['seed'],floor=int(end.state.vector[3]),position=pos,card=e._source._backend.CARD_IDS[cid-1],bottled=bottle,options=positions,
                bottle_refs=end.state.vector[3114:3118],upgraded_exactly_one=True,reached_map=True)
    if j==0:
        rng=random.Random(row['seed']);visits=Counter();actions=[]
        while not end.done and end.state.vector[0]>0 and keys(end) and len(actions)<1000:
            sig=fingerprint(end);visits[sig]+=1
            aid=select(end,keys(end),rng,'survival',visits);end=step(s,end,aid);actions.append(aid)
        result['continuation']=dict(actions=actions,floor=end.state.vector[3],hp=end.state.vector[0],page=end.page,gaps=end.action_gaps)
    return result

def main():
    rows=list(sample.jobs()); inputs=read(sample.HERE/'INPUTS.json')
    jobs=[(r,j) for j in [9,0,1,2,*[i for i in range(19) if i not in (9,0,1,2)]] for r,d in zip(rows,inputs,strict=True)
          if j<sum(not c[2] and c[0] not in ('AscendersBane','CurseOfTheBell') for c in d['permanent'])]
    results=[]
    with ProcessPoolExecutor(3) as pool:
        for result in pool.map(branch,jobs):
            results.append(result)
            if len(results) in (3,6):write(sample.HERE/'INITIAL.json',results)
    assert len(results)==49 and sum(r['bottled'] for r in results)==1
    write(sample.HERE/'RESULT.json',dict(edition=candidate.interface_signature().state_sha256,branches=results))
if __name__=='__main__':main()
