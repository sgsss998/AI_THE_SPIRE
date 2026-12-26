"""Four sealed development recordings through the signed comparator, worker and episode gate."""
import json
from pathlib import Path
from argparse import ArgumentParser
from ..roster_offers import compare,campaign,gate
from ..reptomancer_runner import geometry
from ... import campaign as files
from . import edition

HERE=Path(__file__).resolve().parent

def run(i):
    sig=edition.interface_signature()
    folder=files.HERE/'background_native/development'/f'random0{i}/recording'
    dest=HERE/'evidence'/f'random0{i}'
    dest.mkdir(parents=True,exist_ok=True)
    compare.run(folder,edition.__name__,dest)
    facts=files.read(dest/'REVIEW.json')
    assert facts['passing_in_measured_scope'] and facts['checked_original_inputs']==facts['original_inputs'] and facts['first_problem'] is None
    job=dict(index=i,seed=facts['seed'],strategy='native_transcript',
             original_folder=str(folder.relative_to(files.HERE.parents[1])),native_trace_sha256=files.sha(folder/'ACTIONS.jsonl'))
    index,data=campaign.worker(job,edition.__name__,1500);episode=json.loads(data)
    assert index==i and episode['reason']=='loss'
    gate.verify_episode(episode,job,geometry.describe(sig))
    result=dict(original=i,seed=facts['seed'],true_inputs=facts['original_inputs'],actual_actions=len(episode['actions']),
                original_states=files.read(dest/'COMPARISON.json')['distinct_checked_native_states'],field_groups=facts['field_group_checks'],fields_review=files.sha(dest/'REVIEW.json'),
                complete_comparison=files.sha(dest/'COMPARISON.json'),episode_checks=True,natural_terminal=episode['reason'],
                trace=episode['trace_sha256'],full_repeat=episode['determinism'])
    files.write(dest/'EPISODE.json',result)
    print(i,result['true_inputs'],result['field_groups'],flush=True)

if __name__=='__main__':
    p=ArgumentParser();p.add_argument('indexes',nargs='+',type=int);args=p.parse_args()
    for i in args.indexes:run(i)
