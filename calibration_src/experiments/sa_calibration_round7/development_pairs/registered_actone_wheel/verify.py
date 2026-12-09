import json,gzip
from . import source,edition,original,core_entry
from ...background_native.offscreen_probe import RETAIL

def run():
    io=source.campaign;p=source.HERE;sig=edition.interface_signature().state_sha256
    wheel=io.read(source.old.HERE/'FILES.json');paid=io.read(source.paid.HERE/'FILES.json')
    assert source.old_wheel.interface_signature().state_sha256==wheel['signature']
    assert source.prior.interface_signature().state_sha256==paid['signature']
    previous_rules=io.read(source.old.HERE/'ORIGINAL_RULES.json')
    assert previous_rules['retail']==RETAIL
    assert len(previous_rules['classes']['events.shrines.GremlinWheelGame']['methods'])>=4
    coverage={};branches={}
    for i in (3064,2166):
        s=io.read(p/f'SOURCE_{i}.json');_,old,src=source.job_trace(i);q=io.read(p/f'PAIRED_{i}.json')
        assert q['signature']==sig and s['source']==src and s['registered']==len(old)
        assert [r['position'] for r in q['positions']]==list(range(1,len(s['start']['master'])))
        assert len(set(q['negative']))==8
        for name,seq in q['native'].items():
            doc=io.read(p/f'RETAIL_{name}.json');rows=doc['rows']
            assert doc['input']==io.sha(p/f'SOURCE_{i}.json') and doc['source']==RETAIL and doc['status']=='settled'
            assert doc['peer']==io.sha(source.old.HERE/'peer.py')
            assert doc['fixture_sources']['WheelTrace.java']==io.sha(source.old.HERE/'WheelTrace.java')
            assert doc['fixture_sources']['EventPosition.java']==io.sha(p.parent/'event_deck_selection'/'EventPosition.java')
            assert len(seq)==len(rows)==9 and [r.get('op') for r in rows]==[r['op'] for r in seq]
            start=rows[0];end=rows[-1]
            assert start['rng']==rows[1]['rng'] and start['rng'][-1]+1==end['rng'][-1]
            assert all(row['rng']==end['rng'] for row in rows[2:])
            assert rows[2]['wheel']==4 and start['stats']==end['stats']
            change={'act1_curse':13,'act1_second':2,'act2_tail':22}[name]
            expected=start['deck'][:change]+start['deck'][change+1:]
            assert end['deck']==expected and end['ui']=='MAP'
            if name=='act1_curse':
                assert start['deck'][change][0]=='Writhe' and start['held'][1]==['Du-Vu Doll',2] and end['held'][1]==['Du-Vu Doll',1]
            else:assert start['held']==end['held']
            branches[name]=dict(states=len(seq),removed=start['deck'][change],original=io.sha(p/f'RETAIL_{name}.json'),end=end['stats'])
        n=io.read(p/f'NATURAL_{i}.json');rf=p/f'NATURAL_{i}.json.gz';archive=json.loads(gzip.decompress(rf.read_bytes()))
        assert n['source']==src and n['signature']==sig and n['archive']==io.sha(rf) and n['repeat']['matched']
        assert (n['reason'],n['gaps'],n['first_partial'],n['steps'],n['floor'])==('loss',0,None,301 if i==3064 else 463,6 if i==3064 else 24)
        assert len(archive['actions'])==n['steps'] and archive['actions'][:n['prefix']]==old[:n['prefix']]
        assert archive['actions'][n['prefix']:n['prefix']+3]==[110,110,110] and not archive['semantic_counts']
        coverage[i]=dict(states=len(q['positions']),old=n['registered'],steps=n['steps'],floor=n['floor'],gaps=n['gaps'],negative=len(q['negative']),archive=io.sha(rf))
    scope=io.read(p/'SCOPE.json');rr=io.read(p/'ACT2_REGRESSION.json');control=io.read(p/'OLD_WHEEL_2166.json')
    assert scope['signature']==rr['signature']==sig and len(scope['cases'])==7 and scope['untested_belt_rejected']
    assert control['signature']==wheel['signature'] and control['repeat']['matched'] and control['archive']==rr['old']==io.sha(p/'OLD_WHEEL_2166.json.gz')
    assert rr['new']==io.sha(p/'NATURAL_2166.json.gz') and rr['states']==464 and rr['width']==3652
    assert rr['differences']==[],rr['differences'][:2]
    data=dict(signature=sig,parent=paid['signature'],wheel=wheel['signature'],original=RETAIL,control=rr,coverage=coverage,branches=branches,
              native_states=27,physical_positions=37,rejection_checks=23,scope=scope['cases'])
    io.write(p/'VERIFIED.json',data);return data
if __name__=='__main__':run()
