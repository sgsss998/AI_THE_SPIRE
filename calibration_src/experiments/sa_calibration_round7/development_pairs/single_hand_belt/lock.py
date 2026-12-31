from .source import HERE,SIGN,campaign
from .verify import MODULE

def run():
    rows=campaign.read(HERE/'PAIRS.json');fixed=campaign.read(HERE/'FIXED.json')
    assert rows['edition']==MODULE.interface_signature().metadata() and len(rows['inputs'])==10 and sum(len(x['frames']) for x in rows['inputs'])==60
    n={g['seed']:g for g in fixed}
    assert {k:len(r['changes']) for k,r in n.items()}=={4000064:2,6000029:2} and [n[k]['inputs'] for k in sorted(n)]==[174,168]
    files={f.name:campaign.sha(f) for f in sorted(HERE.iterdir()) if f.is_file() and f.name!='FILES.json'}
    witnesses={}
    for p in sorted(HERE.glob('single-hand-*.json')):
        r=campaign.read(p);assert r['peer_sha256']==files['peer.py'] and r['fixture_sources']['FixtureHand.java']==files['FixtureHand.java']
        assert r['source']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
        assert files[p.name] in {x['source'] for x in rows['inputs']}
        witnesses[p.name]=files[p.name]
    from .candidate import SOURCES
    inputs={p:campaign.sha(campaign.HERE/p) for p in SOURCES}
    fp=campaign.HERE/'regression'/SIGN
    for p in (fp/'PHYSICAL_PARTIAL_MENUS.json',fp/'games.jsonl.gz'):
        inputs[str(p.relative_to(campaign.HERE))]=campaign.sha(p)
    campaign.write(HERE/'FILES.json',dict(signature=rows['edition']['state_sha256'],shape=[3652,224],original_branches=len(witnesses),
        original_states=60,fixed_inputs=sum(g['inputs'] for g in fixed),ordered_old_gaps=4,inputs=inputs,files=files))
if __name__=='__main__':run()
