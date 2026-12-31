import gzip,json
from . import capture,edition
from ..combined_hand_and_sear.campaign import run_job


def run():
    p=capture.HERE;io=capture.io;c=io.read(p/'CASE.json')
    _,encoded=run_job(c['job'],edition.__name__,2000);r=json.loads(encoded)
    assert r['determinism']['matched'] and r['actions'][:432]==c['prefix']
    archive=p/'ROUTE.json.gz';archive.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    summary=dict(signature=edition.interface_signature().state_sha256,archive=io.sha(archive),input=io.sha(p/'CASE.json'),steps=len(r['actions']),
        floor=r['engine_floor'],reason=r['reason'],page=r['page'],gaps=r['incomplete_action_sets'],first_partial=r['first_partial'],cause=r['cause'])
    io.write(p/'NATURAL.json',summary);print(summary,flush=True)


if __name__=='__main__':run()
