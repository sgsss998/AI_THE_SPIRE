"""Recheck original game archives and optionally run their audited campaign jobs on the new width."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
import json
from . import acceptance,campaign,geometry,native_compare
P=Path(__file__).resolve().parent
def check(name,n,worker=True):
    files=campaign.files;folder=files.HERE/'background_native/development'/f'random0{n}/recording'
    out=native_compare.adjudicate(folder,name)
    assert out['naturally_replayed'] and out['passing_in_measured_scope'] and out['first_problem'] is None
    assert out['original_inputs']==out['checked_original_inputs']
    counts=out['panache_countdown_audit'];assert counts['states'] and not counts['mismatches']
    row=dict(game=n,seed=out['seed'],inputs=out['original_inputs'],original_groups=out['field_group_checks'],
             states=out['distinct_checked_native_states'],panache=counts,per_instance=out['card_instance_audit'],original_power_negatives=out.get('counterexample_checks',0))
    if worker:
        j=dict(seed=out['seed'],index=n,strategy='native_transcript',original_folder=str(folder.relative_to(files.HERE.parents[1])),
               native_trace_sha256=files.sha(folder/'ACTIONS.jsonl'),process_rng=dict(source='recorded_original',initial_words=None))
        ix,data=campaign.worker(j,name,1500);record=json.loads(data)
        module=import_module(name)
        with geometry.for_runtime(module):shape=geometry.describe(module.interface_signature());acceptance.episode(record,j,shape)
        assert ix==n and record['determinism']['matched'] and record['reason']=='loss' and record['model_interface']['observation']==3652
        row.update(trace=record['trace_sha256'],audited_process=record['audited_process_sha256'],worker_geometry=record['model_interface'],reason=record['reason'])
    return row
if __name__=='__main__':
    a=ArgumentParser();a.add_argument('--edition',default=campaign.DEFAULT);a.add_argument('--games',type=int,nargs='+',choices=range(1,8),default=list(range(1,8)))
    a.add_argument('--comparison-only',action='store_true');a.add_argument('--output',required=True,type=Path);n=a.parse_args()
    if n.output.exists():a.error('Choose a new evidence file')
    rows=[]
    for k in n.games:
        rows.append(check(n.edition,k,not n.comparison_only));print(k,rows[-1]['inputs'],rows[-1]['states'],flush=True)
        campaign.files.write(n.output,dict(edition=n.edition,signature=import_module(n.edition).interface_signature().metadata(),cases=rows))
