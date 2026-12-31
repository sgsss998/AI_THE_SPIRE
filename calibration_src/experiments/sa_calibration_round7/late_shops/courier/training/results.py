"""Reopen both run manifests and every finished row; summarize without treating incomplete menus as passing."""
import argparse,collections,gzip,json,sqlite3
from pathlib import Path
from .... import campaign as files,courier_process_sales as edition,physical_cards_and_bronze as old
from . import admission,fixed_evidence
HERE=Path(__file__).parent
TERMINAL={'loss','heart_win','act3_win'}
def audit_development(folder):
    meta=files.read(folder/'manifest.json');jobs=meta['jobs'];rows=[]
    with sqlite3.connect(f'file:{folder}/progress.sqlite3?mode=ro',uri=True) as connection:
        for i,raw in connection.execute('SELECT idx,data FROM episodes ORDER BY idx'):
            r=json.loads(raw);admission.check_process(r,jobs[i])
            if not r['determinism']['matched']:raise ValueError('Repeat disagreed')
            rows.append((i,r))
    assert len({tuple(j['process_rng']['initial_words']) for j in jobs})==len(jobs)
    groups=collections.Counter();failure=[]
    for idx,r in rows:
        reasons=[]
        if r['reason'] not in TERMINAL:reasons.append(r['reason'])
        if r['semantic_counts']:reasons.append('semantic_difference')
        if r['incomplete_action_sets']:reasons.append('partial_menu')
        if (r['summary_floor'] is not None or r['reason'] in TERMINAL) and r['summary_floor']!=r['engine_floor']:reasons.append('floor_mismatch')
        for label in reasons:groups[label]+=1
        if reasons:failure.append(dict(index=idx,seed=r['seed'],reasons=reasons,stop=r['reason'],page=r['page'],floor=r['engine_floor'],cause=r['cause'],gaps=r['action_gap_counts'],semantic_counts=r['semantic_counts'],first_partial=r['first_partial']))
    return dict(registered=len(jobs),finished=len(rows),manifest_hash=files.sha(folder/'manifest.json'),strategies=dict(collections.Counter(r['strategy'] for _,r in rows)),
        natural=sum(r['reason'] in TERMINAL for _,r in rows),clean_games=len(rows)-len(failure),outcomes=dict(collections.Counter(r['reason'] for _,r in rows)),
        failing_categories=dict(groups),issues=failure,process_inputs_verified=len(rows),matches_on_repetition=len(rows),class_card_purchases=sum(len(r['process_rng']['purchases']) for _,r in rows))

def audit_fixed():
    folder=files.HERE/'regression'/edition.interface_signature().state_sha256
    baseline=files.HERE/'regression'/old.interface_signature().state_sha256
    if not (folder/'process-manifest.json').exists():return {}
    meta=files.read(folder/'process-manifest.json');jobs=meta['jobs'];registered=files.sha(folder/'process-manifest.json')
    assert len({tuple(j['initial_words']) for j in jobs})==704
    prev={r['seed']:r for r in map(json.loads,gzip.decompress((baseline/'games.jsonl.gz').read_bytes()).splitlines())}
    allrows=[];changes=[]
    for f in sorted((folder/'process-checkpoints').glob('*.json.gz')):
        wrapped=json.loads(gzip.decompress(f.read_bytes()));idx=wrapped['index'];r=wrapped['row'];j=jobs[idx]
        assert wrapped['registration']==registered and r['repeat']['matched'] and r['seed']==j['seed'] and r['repeat']['trace_sha256']==r['trace_sha256']
        assert r['repeat']['process_initial_words']==r['process_rng']['process_initial_words']==j['initial_words']
        a=prev[r['seed']];allrows.append(r)
        if (a['reason'],a['page'],a['engine_floor'],a['actions'])!=(r['reason'],r['page'],r['engine_floor'],r['actions']):
            changes.append(dict(seed=r['seed'],previous=[a['reason'],a['page'],a['engine_floor']],current=[r['reason'],r['page'],r['engine_floor']],actions_changed=a['actions']!=r['actions']))
    result=dict(registered=704,finished=len(allrows),process_inputs_verified=len(allrows),repeated_complete_trajectory_hashes=len(allrows),registration_sha256=registered,
       previous_candidate_sha256=files.sha(baseline/'games.jsonl.gz'),changed_vs_v69=changes,
       natural=sum(r['reason'] in TERMINAL for r in allrows),outcomes=dict(collections.Counter(r['reason'] for r in allrows)),
       partial_games=sum(r['incomplete_action_sets']>0 for r in allrows),class_card_purchases=sum(len(r['process_rng']['purchases']) for r in allrows))
    return result

def native_and_shop():
    recordings=[]
    for number in range(1,5):
        folder=HERE/'originals'/f'random0{number}'
        row=files.read(folder/'EPISODE.json');review=files.read(folder/'REVIEW.json')
        assert row['compare_sha']==files.sha(folder/'COMPARISON.json') and row['review_sha']==files.sha(folder/'REVIEW.json')
        assert review['checked_original_inputs']==review['original_inputs']==row['original_inputs'] and review['passing_in_measured_scope']
        assert not review['first_problem'] and row['determinism']['matched'] and row['reason']=='loss'
        recordings.append({key:row[key] for key in ('seed','original_inputs','actual_actions','state_groups','native_states','reason','process_rng')})
    sweep=files.read(HERE/'SWEEP.json')
    branches=files.read(HERE/'PUBLIC.json')
    assert all(x['bought'] for x in sweep) and branches['repeated_same_words_identical']
    return dict(originals_to_death=recordings,original_inputs=sum(r['original_inputs'] for r in recordings),
                model_actions=sum(r['actual_actions'] for r in recordings),field_group_checks=sum(r['state_groups'] for r in recordings),
                directed_class_card_purchases=len(sweep),directed_development_seeds=len({x['seed'] for x in sweep}),
                actual_original_paired_replacement=branches['natural']['receipt']['replacement'],
                exact_seed_only_original_restock=False)
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--final',action='store_true');args=cli.parse_args()
    result=dict(development=audit_development(files.RUNS/'discovery-courier-200-v70'),fixed=audit_fixed())
    if args.final:
        assert all(g['registered']==g['finished'] for g in result.values())
        result['fixed_public_gate']=fixed_evidence.verify(files.HERE.parents[1],edition.__name__,edition.interface_signature().metadata())
        result['fixed_public_gate']['continued']=fixed_evidence.verify_continuations(files.HERE.parents[1],edition.interface_signature().metadata(),result['fixed_public_gate'])
        restart=files.read(HERE/'RESTART.json')
        assert restart['independently_regenerated_archive_sha256']==result['fixed_public_gate']['archive_sha256']
        result['fixed_restart']=restart
        result['native_and_targeted']=native_and_shop()
        files.write(HERE/'V70_RESULTS.json',result)
    for key,r in result.items():print(key,{k:v for k,v in r.items() if k not in ('issues','changed_vs_v69','originals_to_death')},flush=True)
