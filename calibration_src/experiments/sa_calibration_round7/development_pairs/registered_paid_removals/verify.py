import gzip,json
from . import source,edition,original,rules
from ...background_native.offscreen_probe import RETAIL


def run():
    p=source.HERE;io=source.campaign;sig=edition.interface_signature().state_sha256
    docs={};paths={}
    for i in source.CASES:
        parent=source.case(i);src=io.read(p/f'SOURCE_{i}.json');native=io.read(p/f'PAIRED_{i}.json')
        assert src['case']==io.sha(source.survey.HERE/f'CASE_{i}.json') and src['previous']==source.parent.interface_signature().state_sha256
        assert native['signature']==sig
        n=len(parent['before']['deck'])-1
        assert [r['position'] for r in native['slots']]==list(range(1,n+1))
        assert [r['face'] for r in native['slots']]==[c[0] for c in parent['before']['deck'][1:]]
        assert all(r['gold']==parent['before']['resources'][2]-75 for r in native['slots'])
        set_neg=io.read(p/f'NEGATIVE_{i}.json')
        assert set_neg['signature']==sig and len(set(set_neg['checks']))==18
        names={name for name,(index,_) in original.SCRIPTS.items() if i==index}
        assert set(native['groups'])==names
        for name in names:
            raw=p/f'RETAIL_{name}.json';r=io.read(raw);pair=native['groups'][name];end=r['rows'][-1]
            assert r['seed']==src['job']['seed'] and r['source']==RETAIL and r['status']=='settled' and end['ui']=='MAP'
            assert r['input']==io.sha(p/f'SOURCE_{i}.json') and pair['source']==io.sha(raw)
            assert r['fixture_sources']['PaidTrace.java']==io.sha(p/'PaidTrace.java') and r['peer']==io.sha(p/'peer.py')
            assert r['fixture_sources']['EventPosition.java']==io.sha(p.parent/'event_deck_selection'/'EventPosition.java')
            assert len(pair['rows'])==len(r['rows']) and pair['remaining']==[c[2] for c in end['deck']]
            begin=r['rows'][0];delta=[a-b for a,b in zip(end['stats'][:3],begin['stats'][:3])]
            expected=([0,0,0] if name=='beggar_leave' else [16,0,-35] if name=='cleric_heal' else
                      [0,-3,-75] if name=='beggar_parasite' else [0,0,-75])
            assert delta==expected
            if name=='cleric_curse':assert end['held'][1]==['Du-Vu Doll',1] and begin['held'][1]==['Du-Vu Doll',2]
            else:assert begin['held']==end['held']
            if name=='beggar_belt':assert begin['belt'][0]==['GamblersBrew',False,True] and end['belt'][0]==['Potion Slot',False,False]
            paths[name]=dict(states=len(r['rows']),native=io.sha(raw),stats=end['stats'],denials=r['denied'])
        nat=io.read(p/f'NATURAL_{i}.json');route=p/f'ROUTE_{i}.json.gz';whole=json.loads(gzip.decompress(route.read_bytes()))
        assert nat['signature']==sig and nat['archive']==io.sha(route) and nat['case']==io.sha(p/f'SOURCE_{i}.json')
        assert whole['actions'][:len(parent['actions'])]==parent['actions'] and whole['determinism']['matched']
        assert len(whole['actions'])==nat['actions']>len(parent['actions'])
        assert whole['reason']==nat['reason'] and whole['reason'] in ('loss','unsupported')
        docs[i]=dict(previous=len(parent['actions']),steps=nat['actions'],floor=nat['floor'],reason=nat['reason'],gaps=nat['gaps'],
                     warning_counts=whole['action_gap_counts'],first_warning=nat['first_partial'],slots=n,negative=18,archive=nat['archive'])
    assert sum(r['slots'] for r in docs.values())==63 and sum(r['states'] for r in paths.values())==42
    assert io.read(p/'RULES.json')['game']==RETAIL
    out=dict(signature=sig,parent=source.parent.interface_signature().state_sha256,game=RETAIL,native_paths=paths,whole_simulation=docs,
             controlled_native_states=42,physical_slot_tests=63,negative_tests=54)
    io.write(p/'VERIFIED.json',out);return out

if __name__=='__main__':run()
