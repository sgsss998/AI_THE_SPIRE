import gzip,json
from . import capture,edition
from ..combined_hand_and_sear.campaign import run_job

def run():
    here=capture.HERE;io=capture.io;c=io.read(here/'CASE.json')
    _,data=run_job(c['job'],edition.__name__,2000)
    r=json.loads(data);assert r['determinism']['matched'] and r['actions'][:412]==c['prefix']
    f=here/'ROUTE.json.gz';f.write_bytes(gzip.compress(data.encode(),mtime=0))
    summary=dict(signature=edition.interface_signature().state_sha256,archive=io.sha(f),actions=len(r['actions']),floor=r['engine_floor'],
        outcome=r['reason'],page=r['page'],first_partial=r['first_partial'],causes=r['cause'],gaps=r['incomplete_action_sets'])
    io.write(here/'NATURAL.json',summary);print(summary,flush=True)

if __name__=='__main__':run()
