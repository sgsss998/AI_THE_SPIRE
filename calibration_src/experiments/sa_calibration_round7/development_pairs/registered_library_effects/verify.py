"""Compare full original book lists and actions, then try every book from independent copies of the live position."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native.offscreen_probe import RETAIL
from ..bowl_doll_followups import paired
from ..act_two_registered_grids.paired import fork_test
from ..discovery_after_casualty import natural
from . import source,edition,session,original

book=session.book
def before(i):
    row,e,s,f=source.position(i,edition)
    return e,s,f,source.campaign.read(source.HERE/f'SOURCE_{i}.json')

def check_one(i,name):
    path=source.HERE/f'ORIGINAL_{i}_{name}.json'
    proof=source.campaign.read(path);rows=proof['rows'];trace=proof['trace'];bad={v['index'] for v in proof['rejected']}
    e,s,f,c=before(i);start=rows[0]['deck']
    assert proof['start']==source.campaign.sha(source.HERE/f'SOURCE_{i}.json') and proof['source']==RETAIL
    assert trace['cancel_hidden'] and not trace['selected'] and not trace['confirm_screen']
    assert list(map(int,trace['random']))==c['end'] and [z[:2] for z in trace['physical']]==c['offers']
    assert len(set(z[2] for z in trace['physical']))==20
    actions=[]
    for n,r in enumerate(rows):
        v=f.state.vector;mask=source.city.legal(f);active=f.page==session.PAGE
        screen='GRID' if active else 'MAP' if v[6]==5 else 'EVENT' if v[6]==1 or f.page=='PERMANENT_CARD_LEAVE' else f.page
        assert screen==r['screen'] and list(v[:4])==r['stats'],(i,n,screen,r)
        assert [[e._source._backend.CARD_IDS[cid-1],up] for cid,up in book.deck(v)]==[z[:2] for z in r['deck']]
        expected_relics=[[paired.native_relic(k),num-1] for k,num in book.relics(v)]
        assert expected_relics==r['relics'],(i,n,expected_relics,r['relics'])
        assert [source.city.previous.POTIONS.get(w,'Potion Slot') for w in v[17:17+int(v[16])]]==[z[0] for z in r['belt']]
        rights={70+j for j,(_,use,_) in enumerate(r['belt']) if use}|{105+j for j,(_,_,drop) in enumerate(r['belt']) if drop}
        if screen!='MAP':
            assert set(mask)==rights|set(range(110,110+len(r['options']))),(i,n,mask,rights,f.action_gaps)
        if active:
            assert f.policy_mask==f.supported_actions and not f.action_gaps
            assert r['cards']==trace['physical'] and [r[:2] for r in trace['physical']]==c['offers']
            assert len(set(e._raw.choice_metadata['choices'][k]['source_ref']['base_offset'] for k in range(20)))==20
            assert not r['selected'] and not r['confirm'] and r['deck']==start
            got=[[e._source._backend.CARD_IDS[int(v[323+j*6])-1],int(v[324+j*6])] for j in range(20)]
            assert got==c['offers']
        assert list(book.library.reader().random_state(e._source._env))==(c['rng'] if not n else c['end'])
        task=r.get('task')
        if n in bad:
            denied=70+int(task[3:]) if task.startswith('use') else 173
            assert denied not in mask
            actions.append(dict(original=r['cmd'],rejected=denied))
        elif task:
            a=105+int(task[-1]) if task.startswith('drop') else 110+int(r['cmd'].split()[1])
            prev=f;f=source.city.step(s,f,a)
            assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(prev,a,f)
            actions.append(dict(original=r['cmd'],public=a))
    pick=next(r for r in rows if r.get('task','').startswith('pick'))
    selected=pick['cards'][int(pick['cmd'].split()[1])]
    assert rows[-1]['deck'][:-1]==start and rows[-1]['deck'][-1][:2]==selected[:2]
    assert rows[-1]['deck'][-1][2] not in {c[2] for c in start} and rows[-1]['deck'][-1][2]!=selected[2]
    return dict(case=i,branch=name,native=source.campaign.sha(path),states=len(rows),actions=actions,selected=selected,
                model_offer=c['offers'],original_objects=trace['physical'])

def each(e,s,f,c,j,discard_first):
    if discard_first:
        f=source.city.step(s,f,105)
        assert f.page==session.PAGE and source.city.legal(f)==list(range(110,130))
    first=f;cards=session.current_deck(e);probe=source.city.step(s,f,110+j);new=session.current_deck(e)
    assert not edition.checks.audit_frame(probe) and not edition.checks.audit_transition(first,110+j,probe)
    assert len(new)==len(cards)+1 and new[:-1]==cards
    got=[e._source._backend.CARD_IDS[new[-1][0]-1],new[-1][1]]
    assert got==c['offers'][j] and probe.state.vector[:6]==first.state.vector[:6] and probe.state.vector[10:22]==first.state.vector[10:22]
    assert list(book.library.reader().random_state(e._source._env))==c['end'] and not probe.action_gaps
    return dict(position=j,card=got,dropped=discard_first)
def run():
    comparisons=[];physical=[];full=[]
    for i in source.CASES:
        comparisons.extend(check_one(i,label) for label in original.PLANS[i])
        e,s,f,c=before(i);f=source.city.step(s,f,110)
        assert f.page==session.PAGE
        for drop in ([False,True] if any(c['belt']) else [False]):
            for j in range(20):
                physical.append(dict(index=i,**fork_test(each,e,s,f,c,j,drop)))
        row=source.campaign.read(source.capture.HERE/f'CASE_{i}.json')
        outcome=bind(natural.one,edition=edition)(dict(job=row['job'],prefix=row['actions']))
        assert outcome['unchanged_prefix'] and outcome['decisions']>len(row['actions'])
        full.append(outcome)
        print(i,len(comparisons),len(physical),outcome,flush=True)
    source.campaign.write(source.HERE/'RESULTS.json',dict(signature=edition.interface_signature().state_sha256,
       original_branches=comparisons,physical_choices=physical,natural=full))
if __name__=='__main__':run()
