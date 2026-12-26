"""Check all legal option and potion controls, original UUIDs, resources and permanent inventory."""
from ..bowl_doll_followups.paired import native_relic
from ...background_native.offscreen_probe import RETAIL
from ...event_results import session as event
from . import edition,source

def run(path):
    doc=source.files.read(path);i=doc['index'];case=source.files.read(source.HERE/f'CASE_{i}.json')
    assert doc['case']==source.files.sha(source.HERE/f'CASE_{i}.json') and doc['source']==RETAIL and doc['status']=='settled'
    e,s,f=source.c.replay(edition,case['job'],case['prefix'][:-1]);initial=doc['rows'][0];rows=[];rejections=0
    assert [x['choice_index'] for x in initial['options']]==list(range(3 if case['event']=='BIG_FISH' else 2))
    for j,r in enumerate(doc['rows']):
        v=f.state.vector;legal=source.c.legal(f);assert f.policy_mask==f.supported_actions and not f.action_gaps and not edition.checks.audit_frame(f),(i,r['command'],f.page,f.action_gaps)
        assert list(v[:3])==[r[k] for k in ('hp','max_hp','gold')]
        assert len(r['belt'])==v[16] and [source.c.items.POTIONS.get(w,'Potion Slot') for w in v[17:17+int(v[16])]]==[a[0] for a in r['belt']]
        assert [[native_relic(k),int(n)-1] for k,n in event.relics(v)]==r['relics']
        assert [[e._source._backend.CARD_IDS[k-1],u] for k,u in event.deck(v)]==[a[:2] for a in r['deck']]
        if j and case['event']=='BIG_FISH':
            assert [a[2] for a in r['deck'][:-1]]==[a[2] for a in initial['deck']]
            assert r['deck'][-1][0:2]==['Regret',0] and r['deck'][-1][2] not in [a[2] for a in initial['deck']]
        elif j:assert r['deck']==initial['deck']
        command=r['command'];rows.append(dict(public=f.page,raw=r['screen'],command=command,available=legal,stats=list(v[:3])))
        if r['screen']=='MAP':
            assert j==len(doc['rows'])-1 and v[6]==5 and f.page=='DELEGATED'
            break
        expected={110+a['choice_index'] for a in r['options'] if not a['disabled']}
        for n,(_,drink,drop) in enumerate(r['belt']):
            if drink:expected.add(70+n)
            if drop:expected.add(105+n)
        assert set(legal)==expected,(i,command,legal,expected)
        if j:assert f.page=='EVENT_RESULT' and [z['label'] for z in r['options']]==['Leave']
        if command.startswith('choose '):action=110+int(command.split()[1])
        elif command.startswith('potion discard '):action=105+int(command.split()[2])
        else:
            assert command.startswith('potion use ');action=70+int(command.split()[2]);assert action not in legal
            try:s.step(action,frame_id=f.frame_id,action_version=f.action_version)
            except (ValueError,RuntimeError):rejections+=1
            else:raise AssertionError('Inactive bottle was accepted')
            continue
        b=f;f=source.c.step(s,f,action);assert not edition.checks.audit_transition(b,action,f)
    assert rejections==len(doc['errors'])
    sig=edition.interface_signature().state_sha256;d=source.HERE/'replays'/sig;d.mkdir(parents=True,exist_ok=True);source.files.write(d/path.name.replace('ORIGINAL','PAIRED'),dict(original=source.files.sha(path),signature=sig,rows=rows));print(path.name,'OK',flush=True)
if __name__=='__main__':
    import sys,traceback
    results={}
    for p in sorted(source.HERE.glob(sys.argv[1] if sys.argv[1:] else 'ORIGINAL_*.json')):
        try:run(p)
        except Exception:results[p.name]=traceback.format_exc();print(p.name,results[p.name].splitlines()[-1],flush=True)
    if results:print(results);raise SystemExit(1)
