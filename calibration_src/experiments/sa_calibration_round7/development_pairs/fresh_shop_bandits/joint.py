"""Replay the same sealed, naturally finished original on the 10k discovery candidate."""
from .compare import adjudicate,HERE,campaign,development_start
from ..joint_discovery_replay import edition

def run():
    root=development_start.HERE/'development/random10/recording'
    result=adjudicate(root,edition.__name__,False)
    before=campaign.read(root/'COMPARISON.json')
    assert result['journal_sha256']==before['journal_sha256']
    keys=('seed','original_inputs','checked_original_inputs','naturally_replayed','measured_fields','distinct_checked_native_states',
        'field_group_checks','journal_sha256','first_problem','unbound_or_different','passing_in_measured_scope','representation_only')
    fields={k:result[k] for k in keys}
    campaign.write(HERE/'JOINT10.json',dict(signature=result['signature']['state_sha256'],**fields))
    print(fields['checked_original_inputs'],fields['field_group_checks'],str(fields['first_problem'])[:350],flush=True)
if __name__=='__main__':run()
