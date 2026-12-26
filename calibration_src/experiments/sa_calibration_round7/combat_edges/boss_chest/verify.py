from pathlib import Path
from experiments.sa_calibration_round2.boss.verify_opening import (
    CASES,
    read_case,
    receipt,
)
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round7.death_family.verify import deep, to, step
from experiments.treasure_reward_640 import rules as chest_proof
from .. import survey
from ..residual import boss_prefix
from . import session, candidate

HERE = Path(__file__).resolve().parent


def paths(runtime=candidate):
    return _local_dependencies(boss_prefix.run, candidate=runtime)()


def scenario(aid):
    r = survey.read(HERE.parent / "residual/BOSS_PREFIXES.json")["runs"][0]
    e, s, f = to(candidate, r["seed"], r["route"])
    v = f.state.vector
    assert f.policy_mask == f.supported_actions and deep.allowed(f) == [
        105,
        110,
        111,
        171,
    ]
    assert v[3121] == 1 and v[17:19] == (session.FORGE, 0)
    assert v[322:334] == (2, session.KUNAI, 0, 0, 0, 1, 5, 2, session.KUNAI, 0, 0, 1)
    g = step(s, f, aid)
    w = g.state.vector
    assert w[:6] == v[:6] and w[3121] == 1 and w[706:898] == v[706:898]
    assert w[14] == int(aid == 111) and w[23] == v[23] + (aid == 110)
    assert (w[36] == session.KUNAI) == (aid == 110) and w[32:36] == v[32:36]
    assert (w[17] == 0) == (aid == 105) and w[18] == 0
    if aid == 105:
        assert w[322:334] == v[322:334] and deep.allowed(g) == [110, 111, 171]
    elif aid in (110, 111):
        assert not any(w[322:706]) and deep.allowed(g) == [105, 171]
    else:
        assert w[6:8] == (5,0) and deep.allowed(g)
    first = dict(
        action=aid,
        hp=int(w[0]),
        wallet=int(w[2]),
        key=int(w[14]),
        held=list(w[32:38]),
        potion=w[17],
        page=g.page,
        actions=deep.allowed(g),
    )
    if w[6] != 5:
        done = step(s, g, 171)
        assert (
            done.state.vector[6:8] == (5,0) and deep.allowed(done)
            and done.state.vector[3121]
            and done.state.vector[:6] == v[:6]
        )
    return first


def run():
    p, seed, _ = CASES[0]
    raw, journal = read_case(p, seed)
    receipts = [receipt(p, raw, journal[i], i) for i in (751, 752, 753)]
    g = raw[752]["raw"]["game_state"]
    chest = g["screen_state"]["rewards"]
    after = raw[753]["raw"]["game_state"]
    assert [r["reward_type"] for r in chest] == ["RELIC", "SAPPHIRE_KEY"]
    assert chest[0]["relic"]["id"] == chest[1]["link"]["id"] == "Kunai"
    assert g["potions"][0]["can_discard"] and not g["potions"][0]["can_use"]
    assert (
        after["relics"][-1]["id"] == "Kunai"
        and not after["public_run_keys"]["sapphire"]
        and after["screen_state"]["rewards"] == []
    )
    retail = survey.read(chest_proof.HERE / "RULES.json")
    assert (
        survey.sha(chest_proof.JAR) == retail["retail_jar"]
        and "Kunai" in retail["no_equip_callback"]
    )
    return dict(
        branches=[scenario(a) for a in (105, 110, 111, 171)],
        recorded_claim=receipts,
        original_chest_screen=g["screen_state"],
        original_after=after["screen_state"],
        original_matched_wallet=after["gold"] == g["gold"],
        original_rules_sha256=survey.sha(chest_proof.HERE / "RULES.json"),
        routes=paths(),
        source_sha256={p.name: survey.sha(p) for p in HERE.glob("*.py")},
    )


if __name__ == "__main__":
    result = run()
    survey.write(HERE / "RESULT.json", result)
    print(
        [
            (
                r["seed"],
                r["completed_simulated_inputs"],
                r["first_unmatched"]["sequence"],
            )
            for r in result["routes"]["runs"]
        ]
    )
