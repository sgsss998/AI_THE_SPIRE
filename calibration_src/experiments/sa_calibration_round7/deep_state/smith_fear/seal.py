"""Seal archived study results separately from previously unseen training acceptance."""
from hashlib import sha256
from pathlib import Path
import json
from ... import campaign as io
from . import edition

HERE=Path(__file__).resolve().parent
def seal():
    base=io.read(HERE.parent/'roster_offers/LOCK.json')
    live=edition.interface_signature().metadata()
    assert io.read(HERE/'RESULT.json')['signature']==live
    for source,expected in base['sources'].items():
        assert io.sha(io.HERE/source)==expected,source
    sources={name:io.sha(HERE/name) for name in ('edition.py','session.py','verify.py','originals.py','seal.py')}
    lock=dict(previous_lock=io.sha(HERE.parent/'roster_offers/LOCK.json'),previous_aggregate=base['sha256'],
              source_files=sources,candidate=edition.__name__,signature=live)
    lock['sha256']=sha256(json.dumps(lock,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    io.write(HERE/'LOCK.json',lock)
    rows=[]
    for i in range(1,5):
        path=HERE/'evidence'/f'random0{i}'
        q=io.read(path/'EPISODE.json')
        assert io.sha(path/'COMPARISON.json')==q['complete_comparison'] and io.sha(path/'REVIEW.json')==q['fields_review']
        assert q['full_repeat']['checked'] and q['full_repeat']['matched'] and q['episode_checks']
        rows.append(q)
    result=dict(lock=lock['sha256'],reused_development_originals=4,original_inputs=sum(r['true_inputs'] for r in rows),
                field_groups=sum(r['field_groups'] for r in rows),original_states=sum(r['original_states'] for r in rows),
                original_steps_failed=0,complete_episode_checks=sum(bool(r['episode_checks']) for r in rows),
                retail_trial=io.sha(HERE/'RESULT.json'),episodes=rows)
    assert (result['original_inputs'],result['field_groups'],result['original_states'])==(1005,18610,1009)
    io.write(HERE/'ORIGINALS.json',result)
    print(result['lock'], result['original_inputs'],result['field_groups'],result['complete_episode_checks'])

if __name__=='__main__':seal()
