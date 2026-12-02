"""Compare the same historical policies through natural death or the next independent problem."""
from concurrent.futures import ProcessPoolExecutor
import gzip,json,sys
from . import candidate,capture,survey
from ..registered_dagger_roster.integration import geometry_for
from ..registered_hand_bottle_rules.bark import receipts
from ..registered_family_candidate import campaign
from ....sa_calibration_round7.deep_state.roster_offers import gate
from types import SimpleNamespace
geometry=geometry_for(candidate.runtime,candidate.base.geometry)
geometry.tail=candidate.base.geometry.tail
worker=receipts.build(geometry)
IDS=(5103,5524,5886,6362,6743,8853,9485)

def play(i):
    c=next(x for x in survey.campaign.read(survey.HERE/'SOURCE_52.json')['cases'] if x['index']==i)
    idx,raw=worker(c['job'],candidate.__name__,2000);r=json.loads(raw);prefix=capture.recover(c)
    assert idx==i and r['determinism']['matched'] and campaign.receipt(r,c['job'])==r['audited_process_sha256']
    assert r['actions'][:len(prefix)]==prefix
    sig=candidate.interface_signature()
    with geometry.for_runtime(candidate):
        shape=geometry.describe(sig);receipts.verify_extra(r,shape,gate.verify_extra)
    path=survey.HERE/'routes'/sig.state_sha256;path.mkdir(parents=True,exist_ok=True)
    data=path/f'{i:04}.json.gz';data.write_bytes(gzip.compress(raw.encode(),mtime=0))
    out=dict(index=i,old=len(prefix),actions=len(r['actions']),floor=r['engine_floor'],reason=r['reason'],gaps=r['cause'],first_partial=r['first_partial'],semantic=r['first_semantic'],route=survey.campaign.sha(data))
    survey.campaign.write(path/f'{i:04}.json',out);print(i,out['old'],out['actions'],out['reason'],out['gaps'],flush=True);return out

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(play,map(int,sys.argv[1:]) if len(sys.argv)>1 else IDS))
    if len(rows)==len(IDS):survey.campaign.write(survey.HERE/'NATURAL.json',dict(signature=candidate.interface_signature().state_sha256,cases=rows))
