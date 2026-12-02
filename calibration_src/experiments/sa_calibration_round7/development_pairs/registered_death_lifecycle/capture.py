"""Replay each historical killing input against the current common backend and capture the physical queue."""
from concurrent.futures import ProcessPoolExecutor
import gzip,json,sys
from . import survey
from ..registered_chests_and_transforms import edition
from ..following_combat.capture import replay,step
from ..registered_sentry_boundary.source import snapshot
from ..registered_liquid_return_family.source import snapshot as liquid

def recover(c):
    path=survey.OLD/c['relative']
    assert survey.campaign.sha(path)==c['route']
    return json.loads(gzip.decompress(path.read_bytes()))['row']['actions']
def describe(c):
    inputs=recover(c)
    try:e,s,f=replay(edition,c['job'],inputs[:-1])
    except (RuntimeError,ValueError,AssertionError) as error:return dict(index=c['index'],reason=str(error)[:220])
    def snap(frame):
        snap=liquid(e,frame)
        return dict(snap,page=frame.page,gaps=frame.action_gaps)
    if not f.supported_actions[inputs[-1]]:return dict(index=c['index'],reason='previous input no longer eligible',page=f.page,gaps=f.action_gaps)
    before=snap(f);f=step(s,f,inputs[-1]);after=snap(f)
    row=dict(index=c['index'],signature=edition.interface_signature().state_sha256,action=inputs[-1],job=c['job'],
             old=c['prefix'],old_route=c['route'],before=before,after=after)
    survey.campaign.write(survey.HERE/f'CASE_{c["index"]}.json',row)
    return dict(index=c['index'],page=f.page,gaps=f.action_gaps)
if __name__=='__main__':
    subs=set(map(int,sys.argv[1:]));rows=survey.campaign.read(survey.HERE/'SOURCE_52.json')['cases']
    with ProcessPoolExecutor(3) as pool:
        for r in pool.map(describe,[c for c in rows if c['index'] in subs] if subs else rows):print(r,flush=True)
