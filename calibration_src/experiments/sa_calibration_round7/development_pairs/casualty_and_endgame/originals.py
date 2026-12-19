"""Compare the ten complete original recordings, retaining the ninth run's known timing findings."""
from pathlib import Path
from ..combined_hand_and_sear import suite
from ..fresh_shop_bandits import compare as tenth
from ... import campaign
from . import edition
HERE=Path(__file__).resolve().parent

def run():
    p=HERE/'ORIGINAL9.json'
    nine=campaign.read(p) if p.exists() else suite.run(range(1,10),p,edition.__name__)
    assert nine['signature']==edition.interface_signature().state_sha256 and len(nine['games'])==nine['natural']==9
    dest=tenth.development_start.HERE/'development/random10/recording'
    result=tenth.adjudicate(dest,edition.__name__,False)
    reference=campaign.read(tenth.HERE/'JOINT10.json')
    expected={k:result[k] for k in reference if k!='signature'}
    assert expected=={k:v for k,v in reference.items() if k!='signature'}
    assert result['journal_sha256']==campaign.sha(dest/'ACTIONS.jsonl') and result['naturally_replayed'] and bool(result['first_problem'])==bool(result['unbound_or_different'])
    signature=edition.interface_signature().state_sha256;assert result['signature']['state_sha256']==signature
    campaign.write(HERE/'ORIGINAL10.json',dict(signature=signature,tenth=expected,recordings=10,natural=nine['natural']+1,
       exact=nine['fully_matched']+int(result['passing_in_measured_scope']),original_inputs=nine['original_inputs']+result['checked_original_inputs'],
       field_groups=nine['field_groups']+result['field_group_checks'],ninth_findings=nine['games'][8]['cause_counts']))
    print('10',result['checked_original_inputs'],result['field_group_checks'],flush=True)
if __name__=='__main__':run()
