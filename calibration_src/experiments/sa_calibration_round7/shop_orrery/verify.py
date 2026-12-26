from collections import Counter
from experiments.sa_calibration_round6.reference import read,write,sha
from experiments.sa_calibration_round7.death_family.verify import to,step
from experiments.sa_calibration_round7.wall.verify import legal
from silent_env.runtime import StaleFrameError
from ..shop_range import session as base,audit
from . import original,candidate
HERE=original.HERE

def start():
    r=next(r for r in audit.inputs() if r['seed']==4040746387462698126)
    return to(candidate,r['seed'],r['actions'][:53])

def branch(picks):
    e,s,f=start();before=f;stock=base.stock(e._inner._parent.state.vector)
    f=step(s,f,119);assert f.page=='COMBAT_REWARD' and legal(f)==[110,111,112,113,114,176]
    assert before.state.vector[2]-f.state.vector[2]==173
    real=read(HERE/'ORIGINAL.json');cards=[x[:] for x in real['original']]
    assert real['matches'] and real['matching_rng'] and real['return_receipt']=='RETURN\tNONE\tfalse\ttrue'
    claimed=[];skipped=[]
    for group,choose in picks:
        above=f; f=step(s,f,110+group);assert f.page=='CARD_REWARD'
        faces=[e._source._backend.CARD_IDS[int(f.state.vector[323+j*6])-1]+':'+str(int(f.state.vector[324+j*6])) for j in range(3)]
        assert faces==cards[group] and legal(f)==[110,111,112,177]
        if choose is None:
            f=step(s,f,177);assert f.state.vector[22]==above.state.vector[22];skipped.append(faces)
        else:
            f=step(s,f,110+choose);cid=e._source._backend.CARD_IDS[int(base.deck(f.state.vector)[-1][0])-1]
            assert cid+':'+str(base.deck(f.state.vector)[-1][1])==faces[choose] and f.state.vector[22]==above.state.vector[22]+1
            claimed.append(faces[choose]);cards.pop(group)
        assert f.page=='COMBAT_REWARD' and legal(f)==[*range(110,110+len(cards)),176]
    after=step(s,f,176);assert after.page=='SHOP_ROOM' and 110 in legal(after) and 171 in legal(after)
    shelf=step(s,after,110);assert shelf.page=='SHOP_SCREEN'
    new=base.stock(e._inner._parent.state.vector)
    assert stock[:9]==new[:9] and stock[10:]==new[10:] and new[9]==(0,0,0,0,0)
    # The first old item costs 41 of the remaining 44. Buy it at the retained store.
    raw=e._inner._parent.state.vector
    option=next(110+j for j,(slot,q) in enumerate(base.shop_rows(raw)) if slot==0 and q[5])
    second=step(s,shelf,option)
    assert second.state.vector[2]==3 and second.state.vector[22]==before.state.vector[22]+len(claimed)+1
    result=step(s,step(s,second,178),171);assert result.state.vector[6]==5
    return dict(physical_picks=picks,claimed=claimed,previewed=skipped,gold_after_orrery=shelf.state.vector[2],
                next_item_price=41,gold_after_second_purchase=second.state.vector[2],remaining_groups=len(cards),
                final_page=result.page,final_floor=result.state.vector[3])

def main():
    branches=[[],[(4,None)],*([[(i,j)] for i in range(5) for j in range(3)]),
              [(4,2),(1,1),(2,2),(0,1),(0,2)],[(0,0)]*5]
    results=[branch(q) for q in branches]
    write(HERE/'TRANSACTIONS.json',dict(seed=4040746387462698126,quoted=173,source=sha(HERE/'ORIGINAL.json'),branches=results))
    print('branches',len(results))
if __name__=='__main__':main()
