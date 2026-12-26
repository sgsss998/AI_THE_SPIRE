"""Seal the new original's seven-position Slime Boss run, keeping its original blank-seed proof."""
from ... import campaign
from ...background_native import archive
from ...background_native.development_start import HERE as NATIVE
from ...background_native.offscreen_probe import digest
from ...seven_runner.native_menu import IDENTITIES,normalized
from . import prefix,evidence,observer

def seal():
    root=NATIVE/'development/random09'
    first,second=root/'recording',root/'seven01'
    stop=campaign.read(first/'RESULT.json')
    assert stop['status']=='unsupported_or_error' and '7 slots' in stop['cause'] and stop['actions']==341
    first_seed=campaign.read(first/'AUTOSAVE_SEED.json')
    second_seed=campaign.read(second/'AUTOSAVE_SEED.json')
    assert first_seed['seed_set'] is False and second_seed['seed_set'] is True and first_seed['seed']==second_seed['seed']
    proof=prefix.audit(first,second)
    last=prefix.journal(first/'ACTIONS.jsonl')[-1]['after']['raw']['game_state']
    roster=[(x['id'],x['current_hp']) for x in last['combat_state']['monsters']]
    assert tuple(normalized(k) for k,_ in roster)==IDENTITIES
    receipt=campaign.read(second/'RESULT.json')
    assert receipt['status']=='natural_terminal'
    recorded=campaign.read(second/'COMPARISON.json')
    g=receipt['terminal']['raw']['game_state']
    pre=evidence.initial_bundle(first,root/'first341-portable.tar.gz',stop['status'])
    archive.pack(second,root/'retry-local.tar.gz')
    pub=archive.portable_copy(root/'retry-local.tar.gz',root/'retry-portable.tar.gz')
    campaign.write(root/'PUBLICATION.json',pub)
    result=dict(purpose='development',seed=first_seed['seed'],initial_game_generated=True,initial_stop=stop,
        signed_retry=True,matching_prefix=proof,first_package=pre,retry_package=digest(root/'retry-portable.tar.gz'),
        comparison_sha256=digest(second/'COMPARISON.json'),original_roster=roster,floor=g['floor'],hp=g['current_hp'],gold=g['gold'],
        original_steps=recorded['original_inputs'],executed=recorded['checked_original_inputs'],
        first_problem=recorded['first_problem'],baseline_matched=recorded['passing_in_measured_scope'])
    campaign.write(observer.HERE/'ORIGINAL9.json',result)
    print(result['floor'],result['original_steps'],proof['matching_actions'],result['first_problem'])
if __name__=='__main__':seal()
