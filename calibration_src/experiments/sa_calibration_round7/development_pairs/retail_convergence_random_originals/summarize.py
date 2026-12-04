"""Aggregate only the three declared original-first trials and preserve their denominators."""
import gzip
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
CASES=(1,4,10)

def aggregate():
    results=[json.loads((HERE/f'RESULT_{i:02}.json').read_bytes()) for i in CASES]
    signatures={r['signature'] for r in results}
    assert len(signatures)==1
    receipts=[]
    executed=0
    for r in results:
        rawfile=HERE/f"RAW_{r['game']:02}.json.gz"
        assert hashlib.sha256(rawfile.read_bytes()).hexdigest()==r['raw_hash']
        raw=json.loads(gzip.decompress(rawfile.read_bytes()))
        assert r['naturally_replayed'] and not r['seed_set'] and r['blank_seed_start'] is None
        assert raw['first_problem']==r['first_problem']
        assert (len(raw['rows'])==r['replayed']==r['original']==r['actual_action_checks'])
        acknowledgments={a['index']:a for a in raw['acknowledged_only']}
        for t in raw['rows']:
            if t['status']=='presentation_ack':
                receipt=acknowledgments.pop(t['index'])
                assert receipt['original_command']==t['command'] and receipt['next_decisions']
                receipts.append(dict(game=r['game'],**receipt))
            else:
                assert t['status']=='executed' and not any(t['action_review'][k] for k in ('missing','unbound','unmatched_model_actions'))
                executed+=1
        assert not acknowledgments
        assert all(t['model']==t['native'] for t in r['terminal_pairs']) and r['last_decision_pair']['after']['done']
        assert not r['last_decision_pair']['after']['legal_actions']
    total=lambda key:sum(r[key] for r in results)
    end=json.loads((HERE/'TENTH_TERMINAL.json').read_bytes())
    assert end['final_gameplay_choices_on_both_sides']==0 and end['raw_first_mismatch']==results[-1]['first_problem']
    summary={
        'registered_state_sha256':signatures.pop(),'state_dimension':3657,'action_dimension':224,'development_original_cases':list(CASES),
        'natural_original_inputs':total('original'),'executed_public_actions':executed,'paired_presentation_controls':receipts,'distinct_original_state_boundaries':total('distinct_states'),
        'native_group_comparisons':total('compared_groups'),'all_group_boundaries_passed_games':sum(r['passed'] for r in results),
        'timer_group_comparisons_additional':total('extra_timer_receipts'),'timer_mismatches':total('extra_timer_mismatches'),
        'games_reaching_same_physical_outcome':len(results),'action_mismatches':0,
        'material_differences_while_gameplay_action_remained':0,'terminal_state_discrepancies':end['raw_first_mismatch'],
        'results':[{'game':r['game'],'seed':r['seed'],'inputs':r['original'],'states':r['distinct_states'],'groups':r['compared_groups'],
                    'terminal':r['actual_end'],'passed_all_measured_states':r['passed']} for r in results]}
    (HERE/'SUMMARY.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    return summary
if __name__=='__main__':
    s=aggregate()
    print(s['natural_original_inputs'],s['distinct_original_state_boundaries'],s['native_group_comparisons'])
