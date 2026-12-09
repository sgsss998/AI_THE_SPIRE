"""Record the next independent upgrade-room stop reached by the same registered run on floor 38."""
from pathlib import Path
import gzip,json
from ..registered_forge_upgrade import source as first,edition as parent
from ..following_combat.capture import replay,step
from ..registered_wheel_removal.source import current
from ... import campaign

HERE=Path(__file__).resolve().parent

def inputs():
    old=campaign.read(first.HERE/'NATURAL.json')
    path=first.HERE/'ROUTE.json.gz'
    assert old['signature']==parent.interface_signature().state_sha256 and old['trace']==campaign.sha(path)
    return campaign.read(first.HERE/'SOURCE.json')['job'],json.loads(gzip.decompress(path.read_bytes()))['actions']

def run():
    job,actions=inputs();engine,session,frame=replay(parent,job,actions[:-1])
    before=current(engine,frame);a=actions[-1]
    after=current(engine,step(session,frame,a))
    assert int(before['stats'][3])==38 and a==110 and after['page']=='GRID_UNVERIFIED'
    assert len(before['master'])==36 and len(after['source_rows'])==33
    campaign.write(HERE/'SOURCE.json',dict(job=job,origin=campaign.sha(first.HERE/'ROUTE.json.gz'),before=before,after=after))
    print(before['held'],before['belt'],flush=True)
if __name__=='__main__':run()
