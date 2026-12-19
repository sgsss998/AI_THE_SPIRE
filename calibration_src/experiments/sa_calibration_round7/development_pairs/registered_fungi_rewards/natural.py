"""Follow the registered policy past its first event reward until death or a new gap."""
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from . import candidate,source
from ..registered_dagger_roster.integration import geometry_for
from ..registered_family_candidate import geometry as parent
from ..calibrated_worker import build

candidate.runtime.parent_edition=candidate.base
geometry=geometry_for(candidate.runtime,parent)
worker=build(geometry)


def play(idx):
    case=source.files.read(source.HERE/f'SOURCE_{idx}.json')
    key,payload=worker(case['job'],candidate.__name__,2000)
    row=json.loads(payload)
    assert idx==key and row['determinism']['matched'] and source.campaign.receipt(row,case['job'])==row['audited_process_sha256']
    assert row['actions'][:len(case['prefix'])]==case['prefix'] and len(row['actions'])>len(case['prefix'])
    out=source.HERE/f'ROUTE_{idx}.json.gz'
    out.write_bytes(gzip.compress(payload.encode(),mtime=0))
    result=dict(index=idx,old_length=len(case['prefix']),decisions=len(row['actions']),floor=row['engine_floor'],
                reason=row['reason'],cause=row['cause'],first_partial=row['first_partial'],
                first_semantic=row['first_semantic'],original_prefix_matched=True,route_sha=source.files.sha(out))
    print(idx,result['decisions'],result['floor'],result['reason'],flush=True)
    return result


if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool: rows=list(pool.map(play,source.indices()))
    source.files.write(source.HERE/'NATURAL.json',dict(signature=candidate.interface_signature().state_sha256,rows=rows))
