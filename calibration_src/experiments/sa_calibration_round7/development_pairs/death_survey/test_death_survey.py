from collections import Counter
from experiments.sa_calibration_round7.development_pairs.death_survey import survey,edition,branches

def test_cohort_is_closed_and_only_counts_previously_flagged_development_runs():
    data=survey.campaign.read(survey.HERE/'GROUPS.json')
    source=survey.campaign.read(survey.HERE/'REGISTERED.json')
    assert source['completed']==len(source['completed_indices'])==515
    assert len(source['flagged'])==len(data['cases'])==77
    assert {i for g in data['groups'] for i in g['indices']}==set(source['flagged'])
    assert sum(g['count'] for g in data['groups'])==sum(g['count'] for g in data['physical_encounters'])==77
    assert data['groups'][0]['cause']=='pending_discard' and data['groups'][0]['count']==16
    for case in data['cases']:
        row=survey.campaign.read(survey.HERE/'cases'/f"{case['index']}.json")
        assert row['source_trace']==case['source_trace'] and row['job']['seed']==case['seed']

def test_real_game_moves_the_same_card_into_discard_in_all_six_observed_cases():
    observed=survey.campaign.read(survey.HERE/'ORIGINAL.json')
    assert len(observed['live'])==6 and len({r['seed'] for r in observed['live']})==3
    for r in observed['live']:
        assert r['chosen'] in r['hand'] and r['chosen'] not in r['remaining_hand']
        assert r['discard_after'][-2:]==[r['chosen'],r['source_uuid']]
    assert len(survey.campaign.read(survey.HERE/'ORIGINAL_QUEUE.json')['results'])==6

def test_every_verified_hand_position_and_next_command():
    version=edition.interface_signature().state_sha256
    archive=survey.campaign.read(survey.HERE/'BRANCHES.json')
    assert archive['signature']==version
    exercise=[row for row in archive['cases'] if 'choices' in row]
    assert len(exercise)==14
    assert {r['index'] for r in archive['cases'] if 'choices' not in r}=={2949,4704}
    for row in exercise:
        choices=row['choices'];n=len(choices)
        assert sorted(r['replacement_slot'] for r in choices)==list(range(n))
        assert all(r['chosen_card'] in r['after_discard'] and r['chosen_card'] not in r['after_hand'] and r['next_actions'] for r in choices)
    runs=survey.campaign.read(survey.HERE/'ROUTES.json')
    assert runs['signature']==version and all(r['determinism']['matched'] and r['old_prefix_preserved'] for r in runs['cases'])

def test_live_duplicate_hand_target_has_a_reversible_preview():
    row=branches.inspect(1084)
    assert len(row['choices'])==3
    assert {r['chosen_card'][0] for r in row['choices']}=={320}
    assert len({r['chosen_card'][1] for r in row['choices']})==3

def test_later_unpatched_build_recreates_the_same_physical_stops():
    data = survey.campaign.read(survey.HERE / 'OVERLAP.json')
    assert len(data['cases']) == 16
    assert all(r['identical_raw_actors'] and not r['legal'] and r['cause'] == ['death_boundary_unknown']
               for r in data['cases'])

def test_same_frame_with_a_stale_or_misbound_hand_is_rejected():
    from types import SimpleNamespace
    from experiments.sa_calibration_round7.development_pairs.death_survey import discard

    case = survey.campaign.read(survey.HERE / 'cases' / '1084.json')
    engine, _, frame = branches.open_case(case)
    raw = engine._raw
    env = engine._source._env
    assert discard.menu(frame, raw, env)

    def changed(**fields):
        return SimpleNamespace(packet_sha256=raw.packet_sha256, hand_order=raw.hand_order,
                               choice_metadata={**raw.choice_metadata, **fields})

    assert not discard.menu(frame, changed(packet_sha256='earlier-frame'), env)
    choices = list(raw.choice_metadata['choices'])
    choice = choices[0]
    choices[0] = {**choice, 'source_ref': {**choice['source_ref'], 'public_slot': 1}}
    assert not discard.menu(frame, changed(choices=choices), env)
