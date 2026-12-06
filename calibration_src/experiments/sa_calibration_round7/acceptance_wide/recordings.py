"""Check the wide original worker and independent judge on six existing, fully recorded development games."""
from importlib import import_module
from pathlib import Path
import json

from . import gate, native, runtime
from ..development_pairs.v78 import retail_names


def verify():
    files=runtime.campaign
    name='experiments.sa_calibration_round7.returned_shop_and_card_identity'
    target=files.HERE/'development_pairs/v78/originals'
    assert native.gate.compare is gate.native_check.__globals__['compare'] is retail_names
    assert runtime.audited_worker.__globals__['compare'] is retail_names
    summary=[]
    for i in range(1,7):
        folder=files.HERE/'background_native/development'/f'random0{i}/recording'
        baseline=target/f'random0{i}'
        previous=files.read(baseline/'COMPARISON.json')
        earlier=files.read(baseline/'EPISODE.json')
        current=gate.compare.adjudicate(folder,name)
        assert gate.base.same(previous,current)
        raw=retail_names.previous.adjudicate(folder,name) if i==6 else previous
        for key in ('measured_fields','measurement_limits','checked_original_inputs','original_inputs',
                    'field_group_checks','distinct_checked_native_states','rows','courier_process_evidence'):
            assert gate.base.same(current[key],raw[key]),(i,key)
        assert current['passing_in_measured_scope'] and current['first_problem'] is None
        job=dict(seed=current['seed'],index=i,strategy='native_transcript',original_folder=str(folder.relative_to(files.HERE.parents[1])),
                 native_trace_sha256=files.sha(folder/'ACTIONS.jsonl'),process_rng=dict(source='recorded_original',initial_words=None))
        idx,data=runtime.worker(job,name,1500)
        row=json.loads(data)
        with runtime.geometry.for_runtime(import_module(name)):
            shape=runtime.geometry.describe(import_module(name).interface_signature())
            gate.episode(row,job,shape)
        assert idx==i and row['reason']==earlier['reason']=='loss' and row['determinism']['matched']
        assert row['trace_sha256']==earlier['trace'] and row['process_rng']==earlier['process_rng']
        assert current['checked_original_inputs']==current['original_inputs'] and current['naturally_replayed']
        if i==6:
            assert len(raw['unbound_or_different'])==current['counterexample_checks']==10 and not current['unbound_or_different']
            assert all(c['equivalence'] in ('DexLoss is LoseDexterityPower','sleep phase matches the live original monster')
                       for c in current['verified_power_names_and_phases'])
        summary.append(dict(game=i,seed=current['seed'],inputs=current['original_inputs'],groups=current['field_group_checks'],
                            native_states=current['distinct_checked_native_states'],fields=current['measured_fields'],
                            compared_scope_unchanged=True,negative_amount_controls=current.get('counterexample_checks',0),
                            receipt=row['audited_process_sha256'],process_equals_earlier_comparison=True,
                            trace=row['trace_sha256'],terminal=row['reason'],created_sessions=row['created_sessions'],
                            original_journal=job['native_trace_sha256'],reference_comparison=files.sha(baseline/'COMPARISON.json'),
                            current_equals_reference=True))
        print(i,current['original_inputs'],current['field_group_checks'],flush=True)
    return dict(edition=name,role='existing development recordings, no formal acceptance slots or seeds used',
                source_sha256=files.sha(Path(retail_names.__file__)),fields_and_process_preserved_for_all=True,
                originals=summary,total_inputs=sum(x['inputs'] for x in summary),total_groups=sum(x['groups'] for x in summary),
                real_games_launched=0,formal_seeds_created=0,optimizer_updates=0)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args()
    if a.output.exists():raise ValueError('Choose a new evidence path')
    runtime.campaign.write(a.output,verify())
