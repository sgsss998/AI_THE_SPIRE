"""Bind the early emerald-key policy and all inherited sources before allocating seeds."""
from hashlib import sha256
import json
from .manifest import PROGRAM,ROOT,describe
from .tournament import HERE,read,write

def description():
    base=describe();frozen=read(HERE/'POLICY_MANIFEST.json')
    assert base['sha256']==frozen['sha256']
    paths=(*PROGRAM,'experiments/sa_calibration_round7/deep_state/endgame_search/early_keys.py',
           'experiments/sa_calibration_round2/frontiers/session.py')
    files={str(path):sha256((ROOT/path).read_bytes()).hexdigest() for path in paths}
    fingerprint=sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return dict(sha256=fingerprint,source_sha256=files,parent_sha256=base['sha256'],
                schema='r7-early-keys-v1',entry='experiments.sa_calibration_round7.deep_state.endgame_search.early_keys.game',
                fixed_settings=base['settings'],eligibility='Assign before seeing the seed or outcomes. Normal Silent A20 with the final act enabled.')

if __name__=='__main__':
    result=description();write(HERE/'EARLY_POLICY_MANIFEST.json',result)
    print(result['sha256'],len(result['source_sha256']))
