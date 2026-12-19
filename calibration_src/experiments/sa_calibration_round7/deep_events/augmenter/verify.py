from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from random import Random
from experiments.sa_calibration_round6.reference import read,write
from experiments.wing_removal_640.session import observer,current_deck
from ...episode import select,fingerprint
from ...bonfire_colorless.verify import keys,rejected
from ...grids.verify import step
from . import sample,session,candidate
from silent_env.runtime import StaleFrameError

def trial(row):
    module={'wide':sample.timed_offers,'narrow':sample.split_ending}[row['module']]
    wrapped=candidate.wrap(module);e,s,b,f=sample.at(row,wrapped)
    assert f.page==session.PAGE
    env=e._source._env;ids=e._source._backend.CARD_IDS;original=read(sample.HERE/'ORIGINAL.json')['results'][str(row['seed'])]
    positions=tuple(original['positions']);old=current_deck(e);start=tuple(row['rng'])
    menu=[110+j for j in range(len(positions))]
    assert keys(f)==menu and f.supported_actions==f.policy_mask and not f.action_gaps
    assert not any(f.supported_actions[i] for i in (170,171,172,173)) and all(rejected(s,f,a) for a in (170,171,172,173))
    assert f.state.vector[2684:2684+len(positions)]==tuple(203+i for i in positions)
    for j,pos in enumerate(positions):
        before=f; f=step(s,f,110+j)
        assert f.state.vector[28]==1 and keys(f)==menu and f.supported_actions==f.policy_mask and not f.action_gaps
        assert [i for i in range(len(positions)) if f.state.vector[325+i*6]]==[j] and current_deck(e)==old and session.reader().streams(env)[1]==start
        try:step(s,before,110+j)
        except StaleFrameError:pass
        else:raise AssertionError('stale Augmenter selection accepted')
        f=step(s,f,110+j);assert f.state.vector==before.state.vector and keys(f)==menu
    for first,second,a,r1,b,r2 in original['pairs']:
        test=env.clone();expected=[tuple(c) for i,c in enumerate(old) if i not in (first,second)]
        for n,idx in enumerate((first,second)):
            live=sample.witness().describe(test)
            assert (live['task'],live['required'],live['selected'])==(1,2,n)
            j,=[j for j,(cid,up,i) in enumerate(live['rows']) if i==idx and (cid+1,int(up))==old[idx][:2]]
            assert test.is_valid(81+j) and test.step(81+j)
            if not n:assert tuple(observer().deck(test))==old and session.reader().streams(test)[1]==start
        cards=observer().deck(test)
        assert list(cards[:-2])==expected and [ids[c[0]-1] for c in cards[-2:]]==[a,b] and all(c[1:]==(0,0,False) for c in cards[-2:])
        assert session.reader().streams(test)[1]==tuple(r2)
        stream=session.Sequence(start); ia=positions.index(first);ib=positions.index(second)
        names=[ids[old[pos][0]-1] for pos in (first,second)]
        assert session.expected(names,start)==((a,b),tuple(r2)) and session.expected(names[:1],start)==((a,),tuple(r1))
    # Choose two different same-faced copies where available, in reverse deck order.
    targets=next((p,q) for p in reversed(positions) for q in positions if p>q and old[p][:2]==old[q][:2])
    i,j=targets
    f=step(s,f,110+positions.index(i));leave=step(s,f,110+positions.index(j))
    assert leave.page=='PERMANENT_CARD_LEAVE' and keys(leave)==[110] and not leave.action_gaps
    f=step(s,leave,110);assert f.page=='DELEGATED' and f.state.vector[6]==5
    appended=[ids[c[0]-1] for c in current_deck(e)[-2:]]
    source=next(p for p in original['pairs'] if p[:2]==[i,j]);assert appended==[source[2],source[4]]
    visits=Counter();rng=Random(row['seed']);actions=[];last=None
    while not f.done and f.state.vector[0]>0 and keys(f) and len(actions)<1400:
        visits[fingerprint(f)]+=1;a=select(f,keys(f),rng,'survival',visits);last=f
        f=step(s,f,a);actions.append(a)
    return dict(seed=row['seed'],edition=row['module'],signature=wrapped.interface_signature().state_sha256,first_two=targets,faces=appended,
        event_floor=row['floor'],menu=len(positions),kernel_ordered_choices=len(original['pairs']),public_checked_toggles=len(positions),
        after=dict(actions=actions,steps=len(actions),floor=int(f.state.vector[3]),hp=int(f.state.vector[0]),is_terminal=f.done,
            page=f.page,gaps=f.action_gaps,legal=keys(f),prior=last.page if last else None),translated=row.get('retargeted'))
def main():
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(trial,read(sample.HERE/'INPUTS.json')))
    write(sample.HERE/'RESULTS.json',out)
if __name__=='__main__':main()
