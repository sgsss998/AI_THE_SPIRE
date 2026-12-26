from argparse import ArgumentParser
from pathlib import Path
import json
from .... import campaign as files,courier_process_sales as edition
from . import campaign,gate,geometry
HERE=Path(__file__).parent
def run(i):
    out=HERE/'originals'/f'random0{i}';folder=files.HERE/'background_native/development'/f'random0{i}/recording'
    result=files.read(out/'REVIEW.json');report=files.read(out/'COMPARISON.json')
    assert result['passing_in_measured_scope'] and result['checked_original_inputs']==result['original_inputs']
    job=dict(index=i,seed=result['seed'],strategy='native_transcript',original_folder=str(folder.relative_to(files.HERE.parents[1])),
             native_trace_sha256=files.sha(folder/'ACTIONS.jsonl'),process_rng={'source':'recorded_original','initial_words':None})
    idx,data=campaign.worker(job,edition.__name__,1500);row=json.loads(data)
    assert idx==i and row['reason']=='loss' and row['determinism']['matched']
    gate.verify_episode(row,job,geometry.describe(edition.interface_signature()))
    files.write(out/'EPISODE.json',dict(seed=job['seed'],original=i,original_inputs=result['original_inputs'],actual_actions=len(row['actions']),
               state_groups=result['field_group_checks'],native_states=report['distinct_checked_native_states'],reason=row['reason'],trace=row['trace_sha256'],determinism=row['determinism'],
               process_rng=row['process_rng'],compare_sha=files.sha(out/'COMPARISON.json'),review_sha=files.sha(out/'REVIEW.json')))
    print(i,row['reason'],len(row['actions']),result['original_inputs'],result['field_group_checks'],flush=True)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('index',type=int,nargs='+')
    for i in p.parse_args().index:run(i)
