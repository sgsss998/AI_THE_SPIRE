from collections import Counter
import gzip,json
from experiments.ordinary_reward_hooks193.audit import RETAIL
from . import source,edition,original

def run():
    io=source.campaign;p=source.HERE;sig=edition.interface_signature().state_sha256
    case=io.read(p/'CASE.json');raw=source.source()
    assert case['parent']==source.previous.interface_signature().state_sha256 and case['original']==io.sha(source.registered.survey.HERE/'CASE_4556.json')
    assert case['registered']==len(raw['actions'])==325 and case['after']['page']=='GRID_UNVERIFIED' and not case['after']['options']
    rar=io.read(p/'RARITIES.json');assert rar['jar']==RETAIL and rar['cards']['Ghostly']['tier']=='special'
    pos=io.read(p/'POSITIONS.json');pairs=io.read(p/'PAIRED.json')
    assert pos['signature']==pairs['signature']==sig and len(set(pos['rejected']))==14
    assert [r['position'] for r in pos['rows']]==list(range(1,24))
    start=case['after']['master'];assert [r['face'] for r in pos['rows']]==[c[0] for c in start[1:]]
    assert [r['position'] for r in pos['rows'] if r['face']=='Ghostly']==[21,22,23]
    paths={};total=0
    choices={'basic':2,'common':14,'uncommon':13,'rare':17,'special':22,'registered_pick':20}
    assert set(original.SCRIPTS)==set(pairs['groups'])==set(choices)
    for name,slot in choices.items():
        file=p/f'RETAIL_{name}.json';r=io.read(file);rows=r['rows'];opening=rows[0];end=rows[-1];paired=pairs['groups'][name]
        assert r['source']==RETAIL and r['seed']==case['job']['seed'] and r['input']==io.sha(p/'CASE.json') and r['status']=='settled'
        assert r['fixture_sources']['BonfireTrace.java']==io.sha(p/'BonfireTrace.java') and r['peer']==io.sha(p/'peer.py')
        assert r['fixture_sources']['EventPosition.java']==io.sha(p.parent/'event_deck_selection'/'EventPosition.java')
        assert paired['native']==io.sha(file) and [v['command'] for v in paired['paired']]==[v.get('op') for v in rows]
        master=opening['deck'];assert [r[:2] for r in master]==[c[:2] for c in start] and master[0][0]=='AscendersBane'
        assert len({c[2] for c in master})==24 and end['deck']==master[:slot]+master[slot+1:]
        assert end['ui']=='MAP' and end['held']==opening['held'] and end['keys']==opening['keys']
        assert all(v['rng']==opening['rng'] and v['belt']==[['Potion Slot',False,False]]*2 and v['stats'][2:]==[6,21,2] for v in rows)
        proposed=[v for v in rows if v['ui']=='GRID' and not v['confirm']];assert all(v['shown']==master[1:] for v in proposed)
        tier=rar['cards'][master[slot][0]]['tier'];expected={'basic':[15,33],'common':[20,33],'uncommon':[33,33],'rare':[43,43],'special':[20,33]}[tier]
        assert end['stats'][:2]==expected and next(v for v in rows if v.get('op')=='confirm')['preview_uuid']==master[slot][2]
        if name=='special':
            assert next(v for v in rows if v.get('op')=='undo')['preview_uuid']==master[21][2]!=master[22][2]
        paths[name]=dict(native=io.sha(file),paired=len(rows),position=slot,card=master[slot][0],tier=tier,result=expected)
        total+=len(rows)
    assert total==40
    nat=io.read(p/'NATURAL.json');archive=p/'ROUTE.json.gz';run=json.loads(gzip.decompress(archive.read_bytes()))
    assert nat['signature']==sig and nat['case']==io.sha(p/'CASE.json') and nat['archive']==io.sha(archive)
    assert nat['repeat']['matched'] and nat['steps']==417 and nat['floor']==24 and nat['reason']=='loss' and nat['gaps']==0 and not nat['semantic']
    assert run['actions'][:325]==raw['actions'] and run['actions'][325:330]==[110,110,129,172,110] and not nat['next']
    actual=io.read(p/'REGISTERED_SELECTION.json')
    assert actual['signature']==sig and actual['source']==io.sha(archive) and actual['native']==io.sha(p/'RETAIL_registered_pick.json')
    assert len(actual['rows'])==6 and actual['rows'][-1]['actor_hp']==[33,33] and actual['rows'][-1]['master_size']==23
    doc=dict(signature=sig,parent=case['parent'],original=RETAIL,native_states=total,native_paths=paths,
             positions_by_rarity=dict(Counter(r['tier'] for r in pos['rows'])),positions=23,negative=14,natural=nat)
    io.write(p/'VERIFIED.json',doc);return doc
if __name__=='__main__':run()
