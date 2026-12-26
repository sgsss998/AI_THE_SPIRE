from copy import deepcopy
from dataclasses import replace
import pytest

from experiments.sa_calibration_round7.death_family.verify import to, step
from experiments.sa_calibration_round7.combat_edges.residual import (
    candidate,
    retail,
    session,
    verify,
)

CASES = {r["seed"]: r for r in verify.cases()}


def boundary(seed):
    row = CASES[seed]
    aid = row["actions"][-1]
    e, s, before = to(candidate, seed, row["actions"][:-1])
    after = step(s, before, aid)
    return e, s, before, aid, after


def edit(f, j, val):
    v = list(f.state.vector)
    v[j] = val
    return replace(f, state=replace(f.state, vector=tuple(v)))


def test_native_spore_proc_and_next_strike():
    r = retail.mixed()["frames"]
    assert r[2]["hp"] == [0, 24] and r[1]["vulnerable"] == 2


def test_receipt_requires_exact_two_vulnerable_and_dead_actor():
    e, _, b, _, f = boundary(7221902571535242371)
    w = verify.witness(e)
    j = session.spore_slot(f, w)
    assert j == 0
    assert session.observed_spores(b, f, j, None)
    for idx, val in [(session.VULN, 1), (994, 1), (995, 999), (902, -1)]:
        assert not session.observed_spores(b, edit(f, idx, val), j, None)
    assert not session.observed_spores(f, f, j, None)


def test_lethal_curl_requires_same_physical_target_and_original_block_amount():
    e, s, b, aid, f = boundary(4745600693043748890)
    # curl diagnosis compares underlying unchanged kernel rows against the verified correction.
    raw = verify.survey.backing(s)._source
    w = verify.witness(e)
    j = 1
    assert session.curled(b, raw, aid, w, None)[0] == j
    for changed, action in [
        (edit(b, 1045 + session.old.STATUS["CURL_UP"], 9), aid),
        (b, aid - 10),
        (edit(b, 1048, 1), aid),
    ]:
        assert session.curled(changed, raw, action, w, None) is None
    assert f.state.vector[1048] == 0


def test_regen_scope_excludes_other_actors():
    e, s, _, _, _ = boundary(2069391775382100721)
    raw = verify.survey.backing(s)._source
    w = verify.witness(e)
    assert session.sentry_regen(raw, w)
    tampered = deepcopy(w)
    tampered["rows"][1]["id"] = "DARKLING"
    assert session.sentry_regen(raw, tampered) is None


@pytest.mark.parametrize(
    "seed,skip", [(6494578533077833401, True), (2621193587232573954, False)]
)
def test_all_generated_cards_reach_hand_and_skip_is_typed(seed, skip):
    r = verify.next_step(CASES[seed])
    assert (
        len(r["branches"]) == 3 + skip
        and [b["generated"] for b in r["branches"][:3]] == r["offer"]
    )


def test_offer_requires_the_original_potion_slot_and_visible_card_identity():
    e, s, b, aid, f = boundary(2621193587232573954)
    page = verify.survey.backing(s)
    src = e._source
    raw = e._raw
    assert session.potion_offer(b, aid, page._source, raw, src._backend)
    assert not session.potion_offer(
        b, 71 if aid == 70 else 70, page._source, raw, src._backend
    )
    assert not session.potion_offer(
        b, aid, edit(page._source, 323, 0), raw, src._backend
    )
