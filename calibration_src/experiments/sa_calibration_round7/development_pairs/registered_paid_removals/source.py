from pathlib import Path
from ..registered_eight_grids import survey
from ..registered_wheel_removal.source import current
from ..following_combat.capture import replay,step,legal
from ..registered_reward_and_descendants import edition as parent
from ... import campaign
HERE=Path(__file__).resolve().parent
CASES=(2741,4425,3064)

def case(i):
    doc=campaign.read(survey.HERE/'SURVEY.json')
    entry=next(r for r in doc['cases'] if r['index']==i)
    path=survey.HERE/f'CASE_{i}.json'
    assert campaign.sha(path)==entry['snapshot']
    return campaign.read(path)

def opening(i, edition=parent):
    r=case(i)
    return replay(edition,r['job'],r['actions'][:-1])

def run(i):
    r=case(i);e,s,f=opening(i);a=r['actions'][-1];before=current(e,f);after=current(e,step(s,f,a))
    assert after['page']=='GRID_UNVERIFIED' and not after['options'] and before['stats'][2]==after['stats'][2]+75
    assert len(before['master'])==len(r['after']['deck'])
    out=dict(case=campaign.sha(survey.HERE/f'CASE_{i}.json'),previous=parent.interface_signature().state_sha256,job=r['job'],before=before,after=after,action=a)
    campaign.write(HERE/f'SOURCE_{i}.json',out);print(i,before['held'],before['belt'],len(before['master']),flush=True)

if __name__=='__main__':
    for i in CASES:run(i)
