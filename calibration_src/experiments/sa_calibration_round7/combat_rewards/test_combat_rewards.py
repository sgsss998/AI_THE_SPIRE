import pytest
from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.combat_rewards import survey,verify,controls_verify
from experiments.sa_calibration_round7.event_rewards import verify as events

ROWS={r['seed']:r for r in survey.fixed()}


@pytest.mark.parametrize('seed',[7000021,7000033,8000015,8000017,9000007])
def test_combat_reward_all_claims(seed):
    d=verify.run(ROWS[seed])
    assert d['reached'] and d['ended'] and not d['unsupported'] and d['rewards']


@pytest.mark.parametrize('seed,kind',[(1736316060915723507,'full'),(1002813177993231857,'sozu')])
def test_full_belt_and_sozu_have_different_original_effects(seed,kind):
    row=next(r for r in events.cases() if r['seed']==seed)
    assert controls_verify.evidence(row,kind)['clicked'][-1]==171
