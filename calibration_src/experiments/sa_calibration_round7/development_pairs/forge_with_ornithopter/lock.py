"""Verify the frozen branch evidence before writing the per-file manifest."""
import gzip
import json
from . import edition, source
from .original import TESTS
from ..fixed_hand_bottles import original as base_fixture

def run():
    home = source.HERE
    sha, read = source.campaign.sha, source.campaign.read
    signed = edition.interface_signature().state_sha256
    previous = source.parent.interface_signature().state_sha256
    natural = read(home/'NATURAL.json')
    pairs = read(home/'PAIRS.json')
    negatives = read(home/'NEGATIVE.json')
    assert signed == pairs['signature'] == negatives['signature'] == natural['signature']
    assert previous == negatives['parent'] == read(home/'SOURCE.json')['parent']
    counts = dict(frames=0,actions=0)
    assert [case['label'] for case in pairs['cases']] == list(TESTS)
    for case in pairs['cases']:
        label = case['label']
        original = home/(label+'.json')
        raw = read(original)
        assert raw['status'] == 'settled' and not raw['errors']
        assert case['original_sha'] == sha(original)
        assert raw['fixture_sources']['PickerPosition.java'] == sha(home/'PickerPosition.java')
        frames = case['frames']
        assert len(frames)==len(raw['rows']) and all(len(r['actions'])>0 for r in frames)
        assert frames[-1]['hp']==(64 if 'potion use 0' in raw['script'] else 59)
        counts['frames'] += len(frames)
        counts['actions'] += len(frames)-1
    assert counts == {'frames':34, 'actions':27}
    assert natural['first_different_action'] is None
    archive=home/natural['archive']
    assert sha(archive)==natural['archive_sha256']
    full=json.load(gzip.open(archive))
    assert full['determinism']['matched'] and full['trace_sha256']==natural['candidate']['trace']
    assert natural['previous']['incomplete']==2 and natural['candidate']['incomplete']==0
    assert (full['engine_floor'],len(full['actions']),full['reason']) == (10,184,'loss')
    assert negatives['stale_rejected'] and len(negatives['corrupt_queue'])==3
    files = {f.name:sha(f) for f in sorted(home.iterdir()) if f.is_file() and f.name!='FILES.json'}
    report=dict(module=edition.__name__,core='experiments.sa_calibration_round7.development_pairs.forge_with_ornithopter.core_entry.wrap',
                signature=signed,parent=previous,state_width=3652,action_width=224,original_branches=len(TESTS),
                original=raw['source'],peer_sha256=sha(base_fixture.HERE/'peer.py'),**counts,files=files)
    source.campaign.write(home/'FILES.json',report)
    print(signed,len(files),sha(home/'FILES.json'))
if __name__=='__main__':run()
