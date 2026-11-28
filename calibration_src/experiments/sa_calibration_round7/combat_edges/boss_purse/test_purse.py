import pytest
from experiments.sa_calibration_round7.combat_edges.boss_purse import verify


@pytest.mark.parametrize("a", [110, 111])
def test_separate_purses_in_either_order(a):
    verify.gold(a)


@pytest.mark.parametrize("a", [105, 112, 113, 171])
def test_other_buttons_keep_the_old_wallet_until_claim(a):
    verify.diverge(a)


def test_reject_amount_not_carried_by_dead_looter():
    verify.wrong_purse()
