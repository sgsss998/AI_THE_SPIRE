"""Replay the fresh original through natural death and retain the old and corrected evidence."""
from pathlib import Path
from ... import campaign,settled_rare_and_boss_income as edition
from ...deep_state.historical_routes.current.build_paths.panache.wide import native_compare
HERE=Path(__file__).resolve().parent
def run():
    src=campaign.HERE/'background_native/development/random07/recording'
    old=campaign.read(src/'COMPARISON.json')
    result=native_compare.adjudicate(src,edition.__name__)
    campaign.write(HERE/'SEVENTH.json',result)
    assert result['journal_sha256']==old['journal_sha256'] and result['seed']==old['seed']
    assert len(old['unbound_or_different'])==2 and all(set(r['fields'])=={'deck'} for r in old['unbound_or_different'])
    assert result['naturally_replayed'] and result['checked_original_inputs']==result['original_inputs']==103
    assert not result['first_problem'] and result['passing_in_measured_scope'] and result['panache_countdown_audit']['mismatches']==0
    print(result['seed'],result['original_inputs'],result['field_group_checks'],result['first_problem'],flush=True)
if __name__=='__main__':run()
