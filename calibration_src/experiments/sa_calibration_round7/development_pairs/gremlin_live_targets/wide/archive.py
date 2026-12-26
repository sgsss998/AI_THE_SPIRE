"""Smoke the complete original adjudicator on an existing, naturally finished, blank-seed original."""
from pathlib import Path
from . import compare,edition
from .... import campaign
HERE=Path(__file__).resolve().parent
def run():
    folder=campaign.HERE/'background_native/development/random06/recording'
    z=compare.adjudicate(folder,edition.__name__)
    assert z['naturally_replayed'] and z['passing_in_measured_scope'] and not z['first_problem']
    assert z['checked_original_inputs']==z['original_inputs']==123 and not z['panache_countdown_audit']['mismatches']
    campaign.write(HERE/'ORIGINAL_6.json',{k:z[k] for k in ('seed','signature','checked_original_inputs','original_inputs','field_group_checks','distinct_checked_native_states','first_problem','panache_countdown_audit','counterexample_checks') if k in z})
    print(z['checked_original_inputs'],z['field_group_checks'],z['first_problem'])
if __name__=='__main__':run()
