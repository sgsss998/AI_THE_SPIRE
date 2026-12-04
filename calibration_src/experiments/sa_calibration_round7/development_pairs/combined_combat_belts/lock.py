"""Bind every archived result and the executable sources after full-width independent checks."""
from ..combined_combat.lock import seal
from . import campaign,edition
def run():
    files=campaign.files;p=campaign.HERE
    q=files.read(p/'LIQUID.json');r=files.read(p/'RESULT.json');j=files.read(p/'ORIGINAL_JOB.json')['rows'][0]
    assert q['edition']==edition.interface_signature().metadata() and q['full_choice_set'] and len(q['trials'])==41
    assert len(q['matched_original_enemies'])==len(q['paired_cases'])==4
    assert r['edition']==q['edition']['state_sha256'] and r['original_states']==53
    assert j['game']==6 and j['inputs']==123 and j['audited_process'] and j['reason']=='loss'
    widths=files.read(p/'TRAINER_WIDTHS.json')
    assert widths['same_old_coordinates'] and widths['zero_training_updates'] and [r['state_width'] for r in widths['rows']]==[3446,3652]
    seal(p,campaign,edition,[p.parent/'combined_combat/FILES.json',p.parent/'fixed_bowl/FILES.json',p.parent/'liquid_memory_belt/REGISTRATION.json'])
if __name__=='__main__':run()
