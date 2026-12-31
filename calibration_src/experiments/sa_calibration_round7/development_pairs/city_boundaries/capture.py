import gzip,json
from pathlib import Path
from ... import campaign,process_room_and_chest as parent
from ..following_combat.capture import replay,step
from ..gremlin_thieves.probe import snapshot
HERE=Path(__file__).parent
SEEDS=(7200920478373047171,3534929343670291421)
def run():
    folder=campaign.RUNS/'discovery-courier-200-v76';man=campaign.read(folder/'manifest.json')
    assert man['purpose']!='acceptance'
    jobs={j['seed']:j for j in man['jobs']}
    for p in sorted(folder.glob('shard-*.jsonl.gz')):
        for row in map(json.loads,gzip.open(p,'rt')):
            if row['seed'] not in SEEDS:continue
            job=jobs[row['seed']];actions=row['actions'];e,s,f=replay(parent,job,actions[:-3]);frames=[]
            for a in actions[-3:]:
                frames.append(snapshot(e,f));f=step(s,f,a)
            frames.append(snapshot(e,f));assert not frames[-1]['public'] and f.action_gaps==('death_boundary_unknown',)
            campaign.write(HERE/f"{job['seed']}.json",dict(job=job,actions=actions,frames=frames,trace=row['trace_sha256'],development_shard=campaign.sha(p)))
            print(job['seed'],frames[-2]['piles'][0],frames[-1]['rows'],flush=True)
if __name__=='__main__': run()
