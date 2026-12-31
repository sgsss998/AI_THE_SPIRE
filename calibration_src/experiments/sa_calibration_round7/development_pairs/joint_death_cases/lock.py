"""Seal the independently reproducible inputs, retail comparisons and outcomes for this six-case study."""
import json
from . import edition,source
from ..casualty_and_endgame import campaign as parent
def seal():
    c=source.campaign;h=source.HERE
    sig=edition.interface_signature().state_sha256
    records=c.read(h/'NATURAL.json');assert len(records)==6 and all(r['signed_edition']==sig and r['repeat']['matched'] for r in records)
    assert {r['index'] for r in records if r['reason']=='loss'}=={566,1054}
    assert [(r['index'],r['partial']) for r in records if r['partial']]==[(566,1)]
    negative=c.read(h/'NEGATIVE.json');paired=c.read(h/'PAIRED.json')
    assert paired['signature']==negative['signature']==sig and paired['total_frames']==20 and paired['commands']==16
    assert sum(len(v['rejected']) for v in negative['records'])==28
    retail=set()
    for path in sorted(h.glob('ORIGINAL_*.json')):
        v=c.read(path);assert v['fixture_sources']['ThornsSplit.java']==c.sha(h/'ThornsSplit.java') and len(v['rows'])==5
        retail.add(v['source'])
    assert len(retail)==1
    manifest=c.read(source.OLD/'manifest.json')
    for idx in source.IDS:
        case=c.read(h/f'CASE_{idx}.json')
        assert len(case['prefix'])==case['crossed'] and case['job']==manifest['jobs'][idx]
    index={p.name:c.sha(p) for p in sorted(h.iterdir()) if p.is_file() and p.name!='FILES.json'}
    c.write(h/'FILES.json',dict(signature=sig,geometry=[3652,224],base_receipt=c.sha(parent.HERE/'FILES.json'),
        retail_sha256=next(iter(retail)),discovery_manifest=c.sha(source.OLD/'manifest.json'),files=index))
    print(len(index),c.sha(h/'FILES.json'),sig)
if __name__=='__main__':seal()
