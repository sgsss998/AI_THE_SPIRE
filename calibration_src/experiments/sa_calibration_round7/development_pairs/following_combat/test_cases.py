"""Permanent checks of the recorded independent Java measurements and the replayable natural stops."""

from experiments.sa_calibration_round7.development_pairs.following_combat import capture, edition, session


def test_retail_rules_and_entities():
    original = capture.campaign.read(capture.HERE / 'ORIGINAL.json')
    assert original['checks'] == [
        ['SPLIT', '49', '0', '0'], ['SPLIT', '59', '0', '0'],
        *[['DRAW', str(slot), '1', '2'] for slot in range(3)],
        *[['DISCARD', str(slot), '6', '1'] for slot in range(3)],
        ['HORN','1','1'], ['HORN_REJECT','living','last'], ['PREDATOR','15','2'],
    ]
    assert len(original['method_sources']) == 12
    assert original['separate_original_spawn_positions_sha256'] == capture.campaign.sha(
        capture.campaign.HERE / 'double_split/RETAIL.json'
    )


def test_nil_shuffle_and_horn_draw_have_distinct_receipts():
    cards = tuple((i, i, 0, 1, 1, 0, 0) for i in range(20, 27))
    words = (3, 1, 0)
    old = (((), (), cards, (), ()), (), words)
    correct = ((cards[-1:-6:-1], (), cards[:-5], (), ()), (), words)
    assert session.normal_draw(old, correct)
    extra = ((cards[-1:-7:-1], (), cards[:-6], (), ()), (), words)
    assert not session.normal_draw(old, extra)
    assert not session.normal_draw(old, (correct[0], (), (1, 3, 0)))


def test_archived_counterexamples_belong_to_current_candidate():
    archive = capture.campaign.read(capture.HERE / 'RESULT.json')
    assert archive['signature'] == edition.interface_signature().state_sha256
    expected = {
        4963285894029671703: (116, 5, [0, 1, 2, 3]),
        983492775465905875: (183, 9, [0, -1, 2]),
        3954898568915420294: (271, 8, [0, -1, 2]),
    }
    for row in archive['rows']:
        seed = row['seed']
        stage = row['initial']
        assert (stage['prefix'], len(stage['choices']), stage['start']['positions']) == expected.pop(seed)
        assert row['baseline_status'] == ['death_boundary_unknown']
        for branch in stage['choices']:
            assert len(branch['full_physical_sha256']) == 64
        if seed == 4963285894029671703:
            assert len({b['identity'][1] for b in row['original_grid_branches']}) == 3
        else:
            split = row['first_large_split']
            assert len(split['start']['positions']) == 5
            assert sorted(set(split['start']['positions']) - {-1}) == [0, 1, 2]
    assert not expected


def test_survivor_pick_replacement_undo_and_confirm():
    proof = capture.campaign.read(capture.HERE / 'DISCARDS.json')
    assert proof['prefix'] == 282
    for first in (110, 111, 112):
        branches = [b for b in proof['branches'] if b['first'] == first]
        assert {b['action'] for b in branches} == {110, 111, 172, 179}
        assert {b['original_hand_slot'] for b in branches} == {0, 1, 2}
        undo = next(b for b in branches if b['action'] == 179)
        assert undo['controls'] == [110, 111, 112]
        for change in (b for b in branches if b['action'] in (110, 111)):
            assert change['controls'] == [110, 111, 172, 179]
            assert change['original_hand_slot'] != first - 110


def test_speed_action_and_physical_belt_after_each_attack_choice():
    from experiments.sa_calibration_round7.development_pairs.following_combat import speed_edition
    proof = capture.campaign.read(capture.HERE / 'SPEED.json')
    assert proof['prefix'] == 74 and proof['old_controls'] == [110,111,112,113,114]
    assert proof['signature'] == speed_edition.interface_signature().state_sha256
    assert {(b['belt'],b['attack']) for b in proof['branches']} == {
        (belt,choice) for belt in (None,70,105) for choice in range(110,115)
    }
    for b in proof['branches']:
        assert len(b['pending']) == (2 if b['belt']==70 else 0)
        assert [b['physical_dexterity'], b['physical_turn_end_debit']] == ([5,5] if b['belt']==70 else [0,0])
    assert proof['natural_end']['partial'] == 0


def test_all_three_natural_jobs_reach_their_actual_end():
    from experiments.sa_calibration_round7.development_pairs.following_combat import speed_edition
    result = capture.campaign.read(capture.HERE / 'FINAL_ROUTES.json')
    assert result['signature'] == speed_edition.interface_signature().state_sha256
    assert {(r['seed'],r['floor'],r['steps']) for r in result['rows']} == {
        (4963285894029671703,8,196), (983492775465905875,16,200), (3954898568915420294,16,293)
    }
    for row in result['rows']:
        original = capture.campaign.read(capture.HERE / f"{row['seed']}.json")
        assert row['actions'][:len(original['actions'])] == original['actions']
        assert row['reason'] == 'loss' and row['checks']['matched']
        assert row['partial'] == 0 and row['semantic_counts'] == {}
