import pytest
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from experiments.sa_calibration_round7.liquid_memories.single import candidate,session,verify


def test_repeated_strikes_choose_the_exact_occurrence():
    _,r=verify.cases()[0]
    results=[verify.branch(r,i) for i in range(3)]
    assert len({t['source'][0] for t in results})==1
    assert len({t['arrived'][1] for t in results})==3
    assert all(t['next_actions'] and t['source'][4]==1 and t['arrived'][4]==0 for t in results)


def test_illegal_choice_does_not_move_any_card_and_expired_token_cannot_pick_again():
    _,r=verify.cases()[0]
    e,s,f=verify.to(candidate,r['seed'],r['actions'])
    before=session.objects(e._source._env)
    with pytest.raises(UnverifiedSemanticsError):s.step(169, frame_id=f.frame_id, action_version=f.action_version)
    assert session.objects(e._source._env)==before
    g=verify.step(s,f,110)
    with pytest.raises(StaleFrameError):verify.step(s,f,111)
    assert verify.legal(g)


def test_every_public_offer_survived_and_original_cost_rules_are_recorded():
    import json
    original=json.loads((verify.HERE.parent/'ORIGINAL.json').read_text())
    reports=json.loads((verify.HERE/'RESULT.json').read_text())
    assert original['selected_occurrences']==135 and reports['native']==verify.sha(verify.HERE.parent/'ORIGINAL.json')
    assert len(reports['cases'])==6 and sum(len(r['trials']) for r in reports['cases'])==28
    assert all(t['next_actions'] for r in reports['cases'] for t in r['trials'])
