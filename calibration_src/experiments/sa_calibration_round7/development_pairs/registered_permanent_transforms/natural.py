"""Run every original policy from Neow through death or its next independent problem."""
from concurrent.futures import ProcessPoolExecutor
import gzip,json,sys
from . import campaign,candidate,source
def play(i):
    case=campaign.files.read(source.CASES/f'CASE_{i}.json')
    job=case['job'];key,encoded=campaign.worker(job,campaign.DEFAULT,2000)
    data=json.loads(encoded)
    assert key==i and data['determinism']['matched'] and campaign.receipt(data,job)==data['audited_process_sha256']
    boundary=len(case['prefix'])
    assert data['actions'][:boundary]==case['prefix'],(i,'changed old prefix')
    sig=candidate.interface_signature().state_sha256
    folder=source.HERE/'routes'/sig;folder.mkdir(parents=True,exist_ok=True)
    out=folder/f'{i:04}.json.gz';out.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    r=dict(index=i,signature=sig,old_step=boundary,actions=len(data['actions']),floor=data['engine_floor'],reason=data['reason'],
           next_gap=data['cause'],first_partial=data['first_partial'],first_semantic=data['first_semantic'],route=campaign.files.sha(out))
    campaign.files.write(folder/f'{i:04}.json',r);print(i,r['actions'],r['floor'],r['reason'],r['next_gap'],flush=True);return r
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:cases=list(pool.map(play,map(int,sys.argv[1:]) if len(sys.argv)>1 else source.IDS))
    if len(cases)==len(source.IDS):campaign.files.write(source.HERE/'NATURAL.json',dict(cases=cases,signature=candidate.interface_signature().state_sha256))
