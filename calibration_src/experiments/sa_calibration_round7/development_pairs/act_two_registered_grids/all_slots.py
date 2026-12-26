"""Branch from one real from-Neow checkpoint. Each child gets a separate identical environment."""
from . import source,edition,session
from .paired import fork_test

def augment(e,s,f,pair,positions,original,initial):
    i,j,face_a,face_b,word1,word2=pair
    first=source.step(s,f,110+positions.index(i))
    assert first.page==session.AUG_PAGE and session.current_deck(e)==original and list(session.aug.reader().streams(e._source._env)[1])==initial
    assert sum(first.state.vector[325+6*k] for k in range(len(positions)))==1 and first.state.vector[325+6*positions.index(i)]==1
    result=source.step(s,first,110+positions.index(j));cards=session.current_deck(e);ids=e._source._backend.CARD_IDS
    assert result.page=='PERMANENT_CARD_LEAVE' and source.legal(result)==[110]
    assert cards[:-2]==tuple(row for k,row in enumerate(original) if k not in (i,j))
    assert [ids[n-1] for n,up,_,b in cards[-2:]]==[face_a,face_b] and all(c[1:]==(0,0,False) for c in cards[-2:])
    assert list(session.aug.reader().streams(e._source._env)[1])==word2
    return [i,j,face_a,face_b]
def library(e,s,f,j,drop,initial,case):
    if drop:
        f=source.step(s,f,105)
        assert f.page==session.PAGE and source.legal(f)==list(range(110,130)) and list(session.book.library.reader().random_state(e._source._env))==case['end']
    result=source.step(s,f,110+j);names=e._source._backend.CARD_IDS;cards=session.current_deck(e)
    assert result.page=='PERMANENT_CARD_LEAVE' and source.legal(result)==([110] if drop else [105,110])
    assert cards[:-1]==initial and [names[cards[-1][0]-1],cards[-1][1]]==case['offers'][j]
    assert result.state.vector[:4]==f.state.vector[:4] and list(session.book.library.reader().random_state(e._source._env))==case['end']
    return [j,drop,*case['offers'][j]]
def run(i):
    case=source.campaign.read(source.HERE/f'SOURCE_{i}.json')
    e,s,offer=source.before(i,edition);grid=source.step(s,offer,source.case(i)['actions'][-1]);original=session.current_deck(e)
    if i==1052:
        retail=source.campaign.read(source.HERE/'RETAIL_PAIRS.json');positions=retail['positions'];rows=[]
        for n,pair in enumerate(retail['pairs']):
            rows.append(fork_test(augment,e,s,grid,pair,positions,original,case['rng']))
            if n%100==99:print(i,len(rows),flush=True)
    else:rows=[fork_test(library,e,s,grid,j,drop,original,case) for j in range(20) for drop in (False,True)]
    source.campaign.write(source.HERE/f'ALL_SLOTS_{i}.json',dict(version=edition.interface_signature().state_sha256,branches=len(rows),outcomes=rows))
    print(i,len(rows),flush=True)
if __name__=='__main__':
    for i in (2353,1052):run(i)
