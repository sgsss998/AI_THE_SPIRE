from dataclasses import replace
import pytest
from experiments.sa_calibration_round7.combat_edges.guardian import (
    verify,
    session,
    candidate,
)
from experiments.sa_calibration_round7.death_family.verify import to, step


@pytest.mark.parametrize(
    "seq,aid,kind",
    [
        (729, 2, "energy"),
        (735, 0, "discard"),
        (729, 70, "upgrade"),
        (729, 105, "throw"),
    ],
)
def test_the_original_card_and_potion_controls(seq, aid, kind):
    verify.branch(seq, aid, kind)


def test_terminal_roll_needs_exact_guardian_move_and_lethal_end_turn():
    r = verify.ORIGINAL
    e, s, b = to(candidate, r["seed"], r["actions"][:-1])
    f = step(s, b, 170)
    assert f.state.vector[1000:1003] == (session.ATTACK, 15, 2)
    v = list(f.state.vector)
    v[1002] = 1
    earlier = replace(f, state=replace(f.state, vector=tuple(v)))
    assert session.guardian_terminal(b, 0, earlier, e) is earlier
    assert session.guardian_terminal(b, 170, earlier, e).state.vector[1002] == 2
    v[993] = session.GUARDIAN + 1
    other = replace(f, state=replace(f.state, vector=tuple(v)))
    assert session.guardian_terminal(b, 170, other, e) is other
