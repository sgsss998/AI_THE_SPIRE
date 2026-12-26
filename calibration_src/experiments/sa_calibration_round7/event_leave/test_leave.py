from collections import Counter

from experiments.sa_calibration_round7.event_leave import original, verify
from experiments.sa_calibration_round6.reference import read


def test_archived_original_leave_and_belt_rights():
    evidence = original.run()
    assert len(evidence['actual_pages']) == 15
    for frame in evidence['actual_pages']:
        for potion in frame['belts']:
            assert potion['can_discard'] == (potion['id'] != 'Potion Slot')
            assert not potion['can_use']


def test_empty_juice_and_two_physical_discards():
    cases = {(2935654862775328172, 175): [110],
             (6861608627283077811, 62): [70, 105, 110],
             (7320606567230668575, 28): [105, 106, 110]}
    for job in verify.jobs():
        expected = cases.pop((job[0], len(job[1])), None)
        if expected is not None:
            receipt = verify.execute(job)
            assert receipt['complete'] and receipt['offered'] == expected
    assert not cases


def test_every_flagged_original_seed_and_decision_is_accounted_for():
    baseline = read(verify.HERE/'BASELINE.json')['games']
    results = read(verify.HERE/'RESULT.json')['rows']
    assert {(g['seed'], p['index']) for g in baseline for p in g['points']} == {
        (r['seed'], r['prefix_steps']) for r in results}
    assert all(r['complete'] and r['expected'] == r['offered'] for r in results)
    assert Counter(len(r['extra']) > 0 for r in results) == {False: 106, True: 65}
