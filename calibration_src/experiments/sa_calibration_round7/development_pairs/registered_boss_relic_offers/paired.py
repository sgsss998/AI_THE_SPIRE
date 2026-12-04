"""Compare the registered engine against original objects and actions at every observed decision."""
from itertools import permutations
from . import source,session,edition,original
from ..act_two_registered_grids.paired import fork_test
from ...background_native.offscreen_probe import RETAIL

def observe(e,s,f,doc):
    initial=doc['rows'][0]['deck'];known=None;gift_list=None;results=[]
    for j,row in enumerate(doc['rows']):
        state=source.snap(e,f);visible=source.legal(f);task=row.get('label')
        assert list(state['stats'][:5])==[*row['stats'],row['floor'],row['act']],(j,state['stats'],row['stats'],row['floor'],row['act'])
        assert state['deck']==[c[:2] for c in row['deck']] and state['held']==[item[:2] for item in row['owned']]
        assert list(state['keys'])==row['keys'] and state['belt']==[p[0] for p in row['belt']]
        assert all(not p[1] and not p[2] for p in row['belt'])
        assert row['deck'][:len(initial)]==initial and len(set(c[2] for c in row['deck']))==len(row['deck'])
        assert not edition.checks.audit_frame(f) and not f.action_gaps and f.supported_actions==f.policy_mask,(f.page,f.action_gaps,edition.checks.audit_frame(f))
        action=None
        if row['screen']=='BOSS_REWARD':
            assert f.page=='BOSS_RELIC_PICKER' and set(visible)=={110,111,112,177}
            assert [source.paired.native_relic(r[1]) for r in state['offers'] if r[0]==2]==[x[0] for x in row['shelf']]
            assert state['pools']==row['pools'];action=110+int(row['cmd'].split()[1]);known=row['shelf'][action-110]
        elif row['screen']=='GRID':
            assert row['confirm'] and row['grid'][0][0]=='CurseOfTheBell' and visible==[172] and f.page==session.old.PREVIEW
            assert row['owned'][-1]==known
            assert f.state.vector[322:324]==(1,session.old.gifts.CURSE)
            action=172
        elif row.get('tip'):
            assert task=='dismiss warning' and f.page=='BOSS_BELL_LEAVE_WARNING' and visible==[172]
            action=172
        elif row['screen']=='COMBAT_REWARD':
            assert f.page=='COMBAT_REWARD' and 'proceed' in row['rights']
            assert set(visible)=={171,*range(110,110+len(row['shelf']))}
            actual=[z for z in state['offers'] if z[0]==2]
            assert [source.paired.native_relic(r[1]) for r in actual]==[x[0] for x in row['shelf']]
            assert [source.paired.native_relic(int(f.state.vector[323+6*i])) for i in range(len(actual))]==[x[0] for x in row['shelf']]
            assert row['deck'][-1][0]=='CurseOfTheBell' and len(row['deck'])==len(initial)+1
            assert state['pools']==row['pools']
            if gift_list is None:gift_list=row['shelf']
            for x in row['shelf']:assert x in gift_list
            for x in row['owned'][len(doc['rows'][0]['owned'])+1:]:
                assert (x[0],x[2]) in {(item[0],item[2]) for item in gift_list}
                assert x[2] not in [item[2] for item in row['shelf']]
            if task.startswith('take '):
                idx=int(row['cmd'].split()[1]);item=row['shelf'][idx]
                after=doc['rows'][j+1]['owned'][-1]
                assert task=='take '+item[0] and (after[0],after[2])==(item[0],item[2])
                assert after[1]+1==session.COUNTER[int(actual[idx][1])]
                action=110+idx
            else:
                assert task in ('leave gifts','first leave');action=171
        else:
            assert row['screen']=='MAP' and row['act']==2 and f.state.vector[6]==5
        results.append(dict(screen=row['screen'],page=f.page,action=action,public=visible,stats=row['stats'],shelf=[x[0] for x in row['shelf']]))
        if action is not None:
            before=f;f=source.step(s,f,action)
            assert not edition.checks.audit_transition(before,action,f),(task,edition.checks.audit_transition(before,action,f))
    return results

def permuted(e,s,f,order):
    # Start from the genuine original input history at the actual chest.
    f=source.step(s,f,110);f=source.step(s,f,172)
    v=f.state.vector;start=v[:3];rem=[int(v[323+6*i]) for i in range(3)]
    original_items=tuple(rem);chosen=[]
    for index in order:
        item=original_items[index];pos=rem.index(item);before=f;f=source.step(s,f,110+pos);rem.pop(pos);chosen.append(item)
        assert not edition.checks.audit_transition(before,110+pos,f)
        assert [int(f.state.vector[323+6*j]) for j in range(len(rem))]==rem
        assert set(source.legal(f))=={171,*range(110,110+len(rem))}
    if not order:
        initial=f;f=source.step(s,f,171);assert source.legal(f)==[172]
        f=source.step(s,f,172);assert source.legal(f)==source.legal(initial)
        assert f.state.vector!=initial.state.vector
    f=source.step(s,f,171);v=f.state.vector
    delta=10 if session.PEAR in chosen else 0
    assert v[:3]==(start[0]+delta+int((start[1]-start[0])*.75+.5),start[1]+delta,start[2]) and v[4]==2
    return dict(order=order,chosen=chosen,act2=v[:3])

def run(i):
    d=source.record(i);e,s,f=source.replay(edition,d['job'],d['inputs'][:-1]);results={}
    for label in original.PLANS[i]:
        file=source.HERE/f'RETAIL_{i}_{label}.json';doc=source.campaign.read(file)
        assert doc['source']==RETAIL and doc['status']=='settled' and doc['input']==source.campaign.sha(source.HERE/f'INPUT_{i}.json')
        results[label]=dict(retail=source.campaign.sha(file),states=fork_test(observe,e,s,f,doc))
    paths=[fork_test(permuted,e,s,f,path) for size in range(4) for path in permutations(range(3),size)]
    source.campaign.write(source.HERE/f'PAIRED_{i}.json',dict(signature=edition.interface_signature().state_sha256,original=results,all_prefixes=paths))
    print(i,len(results),sum(len(x['states']) for x in results.values()),len(paths),flush=True)
if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else source.CASES:run(i)
