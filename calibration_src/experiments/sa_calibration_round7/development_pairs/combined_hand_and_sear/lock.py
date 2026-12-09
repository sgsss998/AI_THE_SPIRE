"""Verify this edition's selected release files and bind the complete measured evidence."""
from pathlib import Path

from . import campaign, edition


def run():
    files, root = campaign.files, campaign.HERE
    measured = root / 'verification'
    read = lambda name: files.read(measured / (name + '.json'))
    signature = edition.interface_signature().metadata()
    digest = signature['state_sha256']
    env = files.read(root / 'ENVIRONMENT.json')
    assert env == campaign.environment(edition.__name__) and env['interface'] == signature
    assert [signature['observation_dimension'], signature['actions']] == [3652, 224]
    spawn = files.read(root / 'SPAWN.json')
    assert spawn['signature'] == signature and all(spawn[k]['repeat']['matched'] for k in ('fixed', 'development'))
    originals = read('ORIGINAL9')
    assert originals['signature'] == digest and originals['edition'] == edition.__name__
    assert [originals[k] for k in ('natural', 'fully_matched', 'original_inputs', 'field_groups')] == [9, 8, 2000, 37053]
    for i, game in enumerate(originals['games'], 1):
        assert game == read(f'originals/{i}') and game['signature'] == digest
    raw_ninth = originals['games'][-1]
    assert raw_ninth['checked'] == 345 and raw_ninth['first_problem']['index'] == 129
    assert raw_ninth['cause_counts'] == dict(uncertain_corpse_powers=38, state=23)
    assert originals['games'][7]['verified_auto_burns'] == 6
    audit = read('NINTH_AUDIT')
    assert audit['signature'] == signature
    for name, expected in audit['remeasured_files'].items():
        assert files.sha(measured / name) == expected
        assert files.sha(root.parent / 'card_instances_fresh' / name) == audit['original_files'][name]
    results, living, repeat = read('OUTCOMES_9'), read('LIVING_POWERS_9'), read('RETAIL_REPEAT_9')
    assert results['signature'] == living['signature'] == digest
    assert results['observations'] == 346 and not results['field_differences']
    assert [r['index'] for r in results['legal_menu_differences']] == [238]
    assert not living['differences'] and (living['frames'], living['living_actors']) == (269, 428)
    assert repeat['overlap'] == 341 and not repeat['core_differences'] and not repeat['different_commands']
    fixed, branches = read('ELEVEN_FIXED'), read('NEW_HAND_BRANCHES')
    assert fixed['signature'] == branches['signature'] == signature
    assert fixed['input_count'] == 1855 and len(fixed['cases']) == 11
    assert all(r['hp'] == 0 and not r['new_gaps'] for r in fixed['cases'])
    assert sum(len(r['resolved']) for r in fixed['cases']) == 22
    assert len(branches['mixed']) == 11 and sum(r['original_states'] for r in branches['mixed'].values()) == 61
    assert len(branches['single']) == 10 and sum(len(r['frames']) for r in branches['single']) == 60
    hexaghost = read('HEXA_SEAR')
    assert hexaghost['signature'] == digest and hexaghost['replay']['passing_in_measured_scope']
    assert [r['health'] for r in hexaghost['twins']] == [3, 7, 1]
    seven, nine = read('SEVEN_REGRESSION'), read('NINE_PAIR')
    assert seven['signature'] == nine['signature'] == digest
    assert len(seven['all_public_actions']) == 15 and len(nine['reverse_map']) == 11
    assert nine['rejects_half_dead'] and nine['rejects_foreign_historical_actor'] and nine['wrong_hp_detected']
    natural = read('NATURAL')
    assert natural['signature'] == signature and natural['repeat']['matched']
    assert natural['inputs'] == 387 and natural['floor'] == 29 and natural['reason'] == 'loss'
    growth, fruit, bowls, belt = read('CARD_PAIR'), read('FRUIT'), read('bowl/RESULT'), read('LIQUID')
    assert growth['candidate'] == fruit['signature'] == belt['edition'] == signature
    assert len(growth['pairs']) == 2 and all(not v['old_changes'] and v['new_changes'] for v in growth['pairs'].values())
    assert fruit['frames'] == 30 and len(fruit['branches']) == 7
    assert bowls['edition'] == digest and bowls['original_states'] == 53 and len(bowls['paths']) == 12
    assert belt['full_choice_set'] and len(belt['trials']) == 41 and len(belt['paired_cases']) == 4
    job, ppo = read('ORIGINAL_JOB'), read('PPO')
    assert job['signature'] == digest and job['rows'][0]['audited_process'] and job['rows'][0]['inputs'] == 123
    assert ppo['interface'] == signature and ppo['round_trip'] and not ppo['optimizer_updates']
    assert ppo['selected'] in ppo['legal'] and ppo['parameters_before'] == ppo['parameters_after']
    final_files = sorted([*root.glob('*.py'), root/'REPORT.md', root/'SPAWN.json', root/'ENVIRONMENT.json', *measured.rglob('*.json')])
    inputs = {str(f.relative_to(root)): files.sha(f) for f in final_files}
    release = dict(entry=edition.__name__, signature=digest, runner_sources=len(env['runner_sources']),
                   original_games=9, original_inputs=2000, original_groups=37053, fixed_cases=11,
                   fixed_old_menus=22, controlled_hand_branches=21, controlled_hand_states=121,
                   inputs=inputs, publisher_note='Publish only the files selected here and this manifest.')
    path = root / 'FILES.json'
    if path.exists() and files.read(path) != release:
        raise ValueError('Existing release file differs; use a separate evidence directory.')
    if not path.exists():
        files.write(path, release)
    print(len(inputs), files.sha(path), flush=True)


if __name__ == '__main__':
    run()
