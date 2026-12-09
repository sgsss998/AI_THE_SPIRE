"""Branch every Library offer in the simulator; retain exact native rows/order and both RNG endpoints."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import random
from experiments.sa_calibration_round6.reference import read,write
from experiments.wing_removal_640.session import current_deck
from ...grids.verify import step
from ...episode import select, fingerprint
from ...shop_orrery.kernel import reader
from ..verify import keys,rejected
from . import sample,session,candidate

def branch(params):
    r,j=params;e,s,f=sample.to(r,candidate);prior=f
    before=current_deck(e)
    start=reader().random_state(e._source._env)
    f=step(s,f,110)
    assert f.page==session.PAGE and f.state.vector[9]==session.EVENT['THE_LIBRARY'] and keys(f)==list(range(110,130))
    assert f.policy_mask==f.supported_actions and not f.action_gaps
    original=next(i for i in read(sample.HERE/'ORIGINAL.json')['cases'] if i['seed']==r['seed'])
    assert original['matches'] and original['random_matches'] and list(reader().random_state(e._source._env))==original['game_end']
    names=e._source._backend.CARD_IDS
    ids=[int(f.state.vector[323+k*6]) for k in range(20)]
    assert [names[n-1] for n in ids]==original['game_cards'] and len(set(ids))==20
    for bad in (172,173,171,130):assert rejected(s,f,bad)
    post=step(s,f,110+j)
    assert rejected(s,f,110+j) and current_deck(e)==before+((ids[j],0,0,False),)
    assert post.page=='PERMANENT_CARD_LEAVE' and keys(post)==[110] and post.state.vector[9]==session.EVENT['THE_LIBRARY']
    assert post.state.vector[:3]==prior.state.vector[:3] and post.engine_steps==f.engine_steps+1 and post.policy_mask==post.supported_actions
    end=step(s,post,110)
    assert end.page=='DELEGATED' and end.state.vector[6]==5 and keys(end) and end.engine_steps==post.engine_steps
    row=dict(picked=j,action=110+j,card=original['game_cards'][j],old_deck=len(before),new_deck=len(current_deck(e)),map_floor=end.state.vector[3])
    if j==0:
        rand=random.Random(r['seed']);visits=Counter();actions=[]
        while not end.done and end.state.vector[0]>0 and keys(end) and len(actions)<1000:
            sig=fingerprint(end);visits[sig]+=1
            aid=select(end,keys(end),rand,'survival',visits)
            end=step(s,end,aid);actions.append(aid)
        row['continuation']=dict(strategy='generic survival starting after first book',actions=actions,steps=len(actions),hp=end.state.vector[0],
                                 floor=end.state.vector[3],page=end.page,gaps=end.action_gaps,legal=keys(end))
    return dict(seed=r['seed'],branch=row)
def main():
    cases=list(sample.examples())
    # Run the first, last, and central book of each natural prefix first.
    order=[0,19,10,*[j for j in range(20) if j not in (0,19,10)]]
    with ProcessPoolExecutor(3) as workers:
        rows=[]
        for result in workers.map(branch,[(r,j) for j in order for r in cases]):
            rows.append(result)
            if len(rows) in (3,9):write(sample.HERE/'INITIAL_BRANCHES.json',rows)
    write(sample.HERE/'BRANCHES.json',dict(edition=candidate.interface_signature().state_sha256,rows=rows))
    print(len(rows))
if __name__=='__main__':main()
