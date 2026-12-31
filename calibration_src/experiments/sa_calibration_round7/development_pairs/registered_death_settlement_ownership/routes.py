from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json,gzip,sys
from ..registered_ordinary_lethal import natural as reference
from ..registered_reward_and_selection import edition as old
from ..registered_rooms_and_boss_gifts import edition as wrong
from ..registered_family_candidate import campaign
from . import candidate
HERE=Path(__file__).resolve().parent
EDITIONS={'b77':old,'d28':wrong,'fixed':candidate}
def source(i,edition):
    archive=Path(edition.__file__).resolve().parent;meta=campaign.files.read(archive/'AUDIT_367.json')
    p=archive/'cohort'/meta['signature']/meta['runner']/'routes'/f'{i:04}.json.gz'
    q=json.load(gzip.open(p));r=q['row'];job=q['identity']['job']
    assert job['index']==i and q['identity']['signature']==edition.interface_signature().state_sha256 and campaign.receipt(r,job)==r['audited_process_sha256']
    return job,r,p
def run(spec):
    k,num=spec.split('/');i=int(num);ed=EDITIONS[k];geom=ed.geometry
    job,baseline,path=source(i,wrong)
    worker=reference.parent.baseline.parent.receipts.build(geom)
    pos,raw=worker(job,ed.__name__,2000);r=json.loads(raw);sig=ed.interface_signature()
    assert pos==i and r['determinism']['matched'] and campaign.receipt(r,job)==r['audited_process_sha256']
    with geom.for_runtime(ed):reference.parent.baseline.parent.receipts.verify_extra(r,geom.describe(sig),reference.parent.baseline.parent.gate.verify_extra)
    folder=HERE/'routes'/sig.state_sha256;folder.mkdir(exist_ok=True,parents=True)
    dest=folder/f'{i:04}.json.gz';dest.write_bytes(gzip.compress(raw.encode(),mtime=0))
    if ed is not candidate:
        _,expected,historical=source(i,ed)
        assert r['actions']==expected['actions'] and r['cause']==expected['cause'] and r['reason']==expected['reason']
    data=dict(index=i,edition=k,signature=sig.state_sha256,actions=len(r['actions']),floor=r['engine_floor'],reason=r['reason'],cause=r['cause'],partial=r['first_partial'],semantic=r['first_semantic'],route=campaign.files.sha(dest))
    campaign.files.write(folder/f'{i:04}.json',data)
    print(k,i,data['actions'],data['floor'],r['reason'],r['cause'],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,sys.argv[1:]))
