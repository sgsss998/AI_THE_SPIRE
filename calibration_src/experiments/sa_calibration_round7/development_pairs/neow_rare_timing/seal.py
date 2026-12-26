"""Seal seven independent original/worker matches with the signed model and their retained receipts."""
from pathlib import Path
from ... import campaign,settled_rare_and_boss_income as edition
HERE=Path(__file__).resolve().parent
def run():
    six=campaign.read(HERE/'SIX_PRIOR.json')
    seven=campaign.read(HERE/'SEVENTH_WORKER.json')
    assert six['signature']==edition.interface_signature().metadata()
    rows=[*six['cases'],seven]
    assert [r['game'] for r in rows]==list(range(1,8))
    assert all(r['reason']=='loss' and r['states']==r['inputs']+1 and r['panache']['mismatches']==0 for r in rows)
    assert all(r['worker_geometry']['actions']==224 and r['worker_geometry']['observation']==3446 and len(r['trace'])==len(r['audited_process'])==64 for r in rows)
    native=campaign.HERE/'background_native/development/random07'
    old=campaign.read(native/'REPORT.json');new=campaign.read(HERE/'SEVENTH.json')
    assert old['generated_by_original'] and not old['original_seed_set'] and not old['official_holdout']
    assert old['trace_sha256']==new['journal_sha256'] and new['first_problem'] is None
    result=dict(edition=edition.__name__,signature=edition.interface_signature().state_sha256,development=True,holdout=False,
      inputs=sum(r['inputs'] for r in rows),field_groups=sum(r['original_groups'] for r in rows),states=sum(r['states'] for r in rows),
      cases=rows,portable_sha256=campaign.sha(native/'random07-portable.tar.gz'))
    assert (result['inputs'],result['field_groups'],result['states'])==(1442,26696,1449)
    campaign.write(HERE/'SEVEN_ORIGINALS.json',result)
if __name__=='__main__':run()
