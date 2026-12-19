from pathlib import Path
from ..registered_paid_removals import source as registered
from ..registered_wheel_removal.source import current
from ..registered_reward_and_descendants import edition as previous
from ..following_combat.capture import replay,step,legal
from ... import campaign
HERE=Path(__file__).resolve().parent
def source():
    i=4556;doc=campaign.read(registered.survey.HERE/'SURVEY.json');row=next(r for r in doc['cases'] if r['index']==i)
    path=registered.survey.HERE/f'CASE_{i}.json';assert campaign.sha(path)==row['snapshot']
    return campaign.read(path)
def opening(module=previous):
    r=source();return replay(module,r['job'],r['actions'][:-1])
def run():
    r=source();e,s,f=opening();a=r['actions'][-1];start=current(e,f);f=step(s,f,a);end=current(e,f)
    assert f.page=='GRID_UNVERIFIED' and not legal(f) and len(end['source_rows'])==23 and e._raw.raw_base[26:29]==(8,1,0)
    campaign.write(HERE/'CASE.json',dict(job=r['job'],registered=len(r['actions']),original=campaign.sha(registered.survey.HERE/'CASE_4556.json'),
              before=start,after=end,action=a,parent=previous.interface_signature().state_sha256))
    print(start['held'],end['held'],end['stats'],flush=True)
if __name__=='__main__':run()
