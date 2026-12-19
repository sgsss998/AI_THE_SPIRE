"""Read rewards and first battle stops on the completed process-matched 200-game cohort."""
import gzip
import json
from ... import process_event_and_retain as edition
from ...ordinary_pairs.boundaries import physical
from . import survey
from ...wall.verify import step


def run():
    folder=survey.campaign.RUNS/'discovery-courier-200-v72'
    jobs={j['seed']:j for j in survey.campaign.read(folder/'manifest.json')['jobs']}
    rewards=[];stops=[]
    for file in sorted(folder.glob('shard-*.jsonl.gz')):
        with gzip.open(file,'rt') as source:
            for line in source:
                row=json.loads(line);seed=row['seed'];job=jobs[seed]['process_rng']
                if row['reason'] in survey.campaign.TERMINAL and not row['incomplete_action_sets']:continue
                e,s,f=survey.session(job,seed,edition)
                trace=[]
                for i,a in enumerate(row['actions']):
                    if i>=len(row['actions'])-3:trace.append(physical(e,f))
                    if f.action_gaps and f.page in ('COMBAT_REWARD','CARD_REWARD'):
                        data=survey.observe(e,f)
                        rewards.append(dict(seed=seed,index=i,actions=row['actions'][:i],observed=data,process=job))
                    f=step(s,f,a)
                if row['reason'] not in survey.campaign.TERMINAL:
                    trace.append(physical(e,f))
                    stops.append(dict(seed=seed,actions=row['actions'],process=job,history=trace))
    survey.campaign.write(survey.HERE/'MIXED_REWARDS.json',rewards)
    survey.campaign.write(survey.HERE/'MIXED_STOPS.json',stops)


if __name__=='__main__':
    run()
