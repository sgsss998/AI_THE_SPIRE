"""Audit the new public leave action, inventories and reachable map nodes against retail."""
from ..bowl_doll_followups.paired import native_relic
from ..registered_permanent_grids.verify import RETAIL
from . import capture,edition

def run(i):
    folder=capture.HERE
    case=capture.campaign.read(folder/f'CASE_{i}.json')
    sample=folder/f'FISH_MAPPED_{i}.json'
    original=capture.campaign.read(sample)
    assert original['source']==RETAIL and original['peer']==capture.campaign.sha(folder/'fish_peer.py')
    assert original['source_case']==capture.campaign.sha(folder/f'CASE_{i}.json')
    e,s,f=capture.capture.replay(edition,case['job'],case['actions'][:-1])
    rows=original['rows']
    assert [r['screen'] for r in rows]==['EVENT','EVENT','MAP'] and rows[0]['choices']==['banana','donut','box']
    assert [r['command'] for r in rows[:2]]==['choose 2','choose 0']
    assert rows[1]['choices']==['leave'] and [r for r in rows[1]['options'] if not r['disabled']]==rows[1]['options']
    assert rows[1]['deck'][:-1]==rows[0]['deck'] and rows[1]['deck'][-1][:2]==['Regret',0]
    assert rows[1]['deck'][-1][2] not in [x[2] for x in rows[0]['deck']]
    assert rows[1]['relics'][:-1]==rows[0]['relics'] and rows[1]['relics'][-1]==['Potion Belt',-1]
    assert rows[1]['belt']==['Potion Slot']*4
    results=[]
    for j,row in enumerate(rows):
        v=f.state.vector
        assert list(map(int,v[:3]))==[row[k] for k in ('hp','max_hp','gold')]
        assert [[native_relic(k),n-1] for k,n in capture.capture.items.relics(v)]==row['relics']
        deck=[[e._source._backend.CARD_IDS[k-1],n] for k,n in capture.capture.items.deck(v)]
        assert deck==[card[:2] for card in row['deck']]
        assert int(v[16])==len(row['belt']) and not any(v[17:22])
        controls=capture.capture.legal(f);expected=[110,111,112] if j==0 else [110]
        if j<2:assert controls==expected and not f.action_gaps and f.policy_mask==f.supported_actions
        else:
            columns=[int(c['parameters'][0]) for c in e._raw.choice_metadata['choices'] if c['kind_name']=='MAP_NODE' and c['legal']]
            assert columns==[int(x.removeprefix('x=')) for x in row['choices']],(columns,row['choices'])
        assert not edition.checks.audit_frame(f)
        results.append(dict(step=j,screen=row['screen'],page=f.page,available=controls,hp=int(v[0]),gold=int(v[2]),belt=int(v[16])))
        if j<2:
            a=case['actions'][-1] if j==0 else 110
            prev=f;f=capture.capture.step(s,f,a)
            assert not edition.checks.audit_transition(prev,a,f)
    capture.campaign.write(folder/f'PAIRED_{i}.json',dict(signature=edition.interface_signature().state_sha256,
        source=capture.campaign.sha(sample),rows=results,next_columns=columns))
    print(i,columns,flush=True)
if __name__=='__main__':
    import sys
    for i in sys.argv[1:]:run(int(i))
