import pytest
from dataclasses import replace
from experiments.sa_calibration_round7.combat_edges.boss_chest import session, verify


@pytest.mark.parametrize("action", [105, 110, 111, 171])
def test_each_linked_chest_control(action):
    verify.scenario(action)


def test_unknown_inventory_or_counter_does_not_enter():
    v = [0] * 120
    v[23] = 2
    v[32:36] = [session.RING, 0, session.TEA, 0]
    assert session.holders(tuple(v))
    for i, new in ((23, 1), (32, session.KUNAI), (35, 3), (51, 1)):
        w = v.copy()
        w[i] = new
        assert not session.holders(tuple(w))
