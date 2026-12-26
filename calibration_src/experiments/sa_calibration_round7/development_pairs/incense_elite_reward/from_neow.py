"""Drive the retail game through the elite reward and on to the recorded potion on floor seven."""
from . import original,edition
from ..joint_reward_stops import source,elite_live,elite_prefix

def run():
    retained=source.campaign.read(original.HERE/'SUCCESSOR.json')
    job=retained['job'];e,s,f=source.replay(edition,job,[]);steps=[]
    for a in retained['actions']:
        before=elite_prefix.snapshot(e,f);f=source.step(s,f,a)
        steps.append(dict(before=before,after=elite_prefix.snapshot(e,f),action=a))
    path=original.HERE/'FULL_PREFIX.json'
    source.campaign.write(path,dict(job=job,seed=job['seed'],edition=edition.__name__,
        completion='original_picker_reached',signature=edition.interface_signature().state_sha256,rows=steps))
    elite_live.run(path)
if __name__=='__main__':run()
