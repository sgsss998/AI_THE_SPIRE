"""Pin the unseen original recording, its independently driven alternate targets, and both full Gym replays."""
from pathlib import Path
from . import compare,edition,original,paired
from ...background_native.offscreen_probe import RETAIL
from ..registered_round23_corpse_clock import original as shared
files=paired.files
HERE=edition.HERE

def run():
    inputs=shared.native.archive(27)
    baseline=paired.reference.read(HERE/'baseline/originals/27.json.gz')
    measured=paired.reference.read(HERE/'originals/27.json.gz')
    older=files.read(inputs/'COMPARISON.json')
    journal=files.sha(inputs/'ACTIONS.jsonl')
    assert baseline['signature']['state_sha256']==edition.earlier.base.interface_signature().state_sha256
    for doc in (older,baseline,measured):
        assert doc['seed']==12256274697689092926 and doc['journal_sha256']==journal and doc['naturally_replayed']
        assert doc['original_inputs']==doc['checked_original_inputs']==236
    assert measured['signature']['state_sha256']==edition.interface_signature().state_sha256
    assert baseline['unbound_or_different']==older['unbound_or_different']
    assert [z['index'] for z in baseline['unbound_or_different']]==[13,14,143,144,195,196]
    assert measured['unbound_or_different']==baseline['unbound_or_different'][2:]
    assert measured['field_group_checks']==baseline['field_group_checks']==4333
    changed={r['index']:sorted(k for k in set(r)|set(t) if r.get(k)!=t.get(k)) for r,t in zip(baseline['rows'],measured['rows'],strict=True) if r!=t}
    assert set(changed)=={13,14}
    assert baseline['terminal_pairs']==measured['terminal_pairs']
    r23=paired.reference.read(HERE/'originals/23.json.gz')
    prior=paired.reference.read(edition.earlier.HERE/'originals/23.json.gz')
    assert r23['field_group_checks']==2452 and r23['checked_original_inputs']==132 and r23['unbound_or_different']==[]
    assert r23['rows']==prior['rows'] and r23['terminal_pairs']==prior['terminal_pairs']
    branches=files.read(HERE/'PAIRED.json');assert branches['signature']==measured['signature']['state_sha256']
    for name,v in branches['branches'].items():
        doc=paired.reference.read(HERE/f'ORIGINAL_{name}.json.gz')
        assert v['original']==files.sha(HERE/f'ORIGINAL_{name}.json.gz') and doc['journal']==journal and doc['source']==RETAIL
        assert doc['status']=='settled' and (doc['prefix']==13 if name=='other' else doc['prefix']==15)
        assert v['observed_updates']==len(doc['updates'])
    assert set(branches['branches'])=={'immediate','split','other'}
    assert [r['operation'] for r in branches['branches']['split']['public_wait_receipts']]==['wait_discard_landing','wait_struck_creature_death_timer']
    byte=files.read(HERE/'BYTECODE.json');assert byte['cleanup']['method']=='updateDeathAnimation()V'
    assert byte['exordium.LouseNormal']['inherits_cleanup'] and byte['exordium.LouseDefensive']['inherits_cleanup']
    paths=['edition.py','original.py','paired.py','compare.py','audit.py','bytecode.py','BYTECODE.json','PAIRED.json',
          'originals/23.json.gz','originals/27.json.gz','originals/23.json','originals/27.json','baseline/originals/27.json.gz',
          *(f'ORIGINAL_{k}.json.gz' for k in branches['branches'])]
    meta=dict(previous=baseline['signature']['state_sha256'],replaces=prior['signature']['state_sha256'],signature=branches['signature'],
         previous_manifest=files.sha(edition.earlier.HERE/'PUBLISH.json'),sources={k:files.sha(inputs/k) for k in ('ACTIONS.jsonl','RESULT.json','COMPARISON.json')},
         seed=measured['seed'],files={k:files.sha(HERE/k) for k in paths},original_jar=RETAIL,
         corrected_rows=changed,unchanged_rows=236-len(changed),remaining=measured['unbound_or_different'],terminal=measured['terminal_pairs'],
         public_replays={'23':dict(inputs=132,field_groups=2452,remaining=0),'27':dict(inputs=236,field_groups=4333,remaining=4)},
         branch_observations=branches['branches'],scope='A physical Strike killing one ordinary louse while a second louse remains alive, with exactly one visible Weak or Poison status on the target; independently preserves previously verified four-gremlin behavior.')
    files.write(HERE/'PUBLISH.json',meta);print(meta['signature'],files.sha(HERE/'PUBLISH.json'),changed,flush=True)
if __name__=='__main__':run()
