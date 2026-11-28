from collections import Counter
from hashlib import sha256
from pathlib import Path
import subprocess
from experiments.ordinary_reward_hooks193.audit import JAR, RETAIL, ARCHIVE, dump
from experiments.sa_calibration_round2.boss.verify_opening import CASES, read_case
from experiments.sa_calibration_round7.death_family.verify import deep, to, step
from .. import survey
from ..boss_purse import audit, routes
from . import candidate

HERE = Path(__file__).resolve().parent
ORIGINAL = survey.read(audit.HERE / "ROUTES.json")[0]
MISSING = {729: 2, 730: 1, 731: 0, 732: 0, 733: 0, 735: 0, 736: 0}


def branch(k, aid, kind):
    e, s, f = to(
        candidate,
        ORIGINAL["seed"],
        [r["aid"] for r in ORIGINAL["receipts"] if r["seq"] < k],
    )
    v = f.state.vector
    g = step(s, f, aid)
    w = g.state.vector
    assert (
        all(w[i + 1] == v[i + 1] for i in (993, 1045))
        and f.policy_mask == f.supported_actions
    )
    if kind == "energy":
        assert w[954] == v[954] + 2 and w[901] == v[901] - 1
        h = step(s, g, 170)
        assert not h.done and h.state.vector[901] == 5 and h.state.vector[954] == 0
        return dict(
            seq=k, action=aid, after_energy=w[901], next_turn_energy=h.state.vector[901]
        )
    if kind == "discard":
        assert w[900] == v[900] + 8 and w[901] == v[901] - 1
        chosen = step(s, g, 110)
        done = step(s, chosen, 172)
        assert 170 in deep.allowed(done) and done.state.vector[903] == w[903] - 1
        return dict(
            seq=k,
            action=aid,
            after_block=w[900],
            discarded=deep.hand(g, e)[0] if hasattr(deep, "hand") else int(w[1253]),
            after_hand_size=done.state.vector[903],
        )
    assert w[17] == 0 and w[18] == v[18] and w[901] == v[901]
    cards = lambda x: tuple((x[i], x[i + 1]) for i in range(1253, 1313, 6) if x[i])
    if kind == "throw":
        assert cards(w) == cards(v)
    else:
        assert [a for a, _ in cards(w)] == [a for a, _ in cards(v)] and sum(
            b for _, b in cards(w)
        ) > sum(b for _, b in cards(v))
    return dict(
        seq=k, action=aid, potion_after=w[17], hand_before=cards(v), hand_after=cards(w)
    )


def original_rules():
    names = (
        "cards.green.Outmaneuver#use",
        "cards.green.Survivor#use",
        "monsters.AbstractMonster#updateDeathAnimation",
    )
    actual = dump(names)
    hashes = {}
    for key, method in zip(
        names,
        (
            ("EnergizedPower.<init>",),
            ("GainBlockAction.<init>", "DiscardAction.<init>"),
            ("ArrayList.clear",),
        ),
    ):
        name = key.split("#")[0]
        text = "\n".join(next(iter(actual[name].values())))
        assert all(k in text for k in method)
        hashes[key] = sha256(text.encode()).hexdigest()
    mod = JAR.parent / "mods/CommunicationMod.jar"
    out = subprocess.check_output(
        [
            str(JAR.parent / "jre/bin/java"),
            "-cp",
            str(ARCHIVE / "oracle_work/tools/classes")
            + ":"
            + str(JAR.parent / "ModTheSpire.jar"),
            "DumpNativeBytecode",
            str(mod),
            "communicationmod.GameStateConverter",
        ],
        text=True,
    )
    method = next(m for m in out.split("METHOD ") if "LDC_W move_hits" in m)
    assert all(
        t in method
        for t in (
            "EnemyMoveInfo.nextMove",
            "EnemyMoveInfo.isMultiDamage",
            "LDC_W move_hits",
            "EnemyMoveInfo.multiplier",
            "basemod.ReflectionHacks.getPrivate",
        )
    )
    assert survey.sha(JAR) == RETAIL
    return dict(
        jar=RETAIL,
        communication_mod=survey.sha(mod),
        methods=hashes,
        monster_serializer=sha256(method.encode()).hexdigest(),
    )


def levels(a):
    groups = {}
    for label in (
        "pre-action",
        "endpoint",
        "original status query",
        "original confirmation",
        "boss",
    ):
        rows = [
            r
            for r in a["records"]
            if r["mode"] == label or label == "boss" and r["room"] == "MonsterRoomBoss"
        ]
        groups[label] = dict(
            frames=len(rows),
            checks=sum(len(r["compared"]) for r in rows),
            different=dict(Counter(k for r in rows for k in r["differences"])),
        )
    return groups


def run():
    rr = routes.run(candidate, CASES[0])
    assert (
        len(rr["boss_actions"]) == 59
        and len(rr["actions"]) == 316
        and rr["terminal"]["matched"]
        and not rr["stop"]
    )
    survey.write(HERE / "ROUTE.json", rr)
    a = audit.audit(candidate, rr, CASES[0])
    survey.write(HERE / "AUDIT.json", a)
    raw, _ = read_case(*CASES[0][:2])
    for k, i in MISSING.items():
        card = raw[k]["raw"]["game_state"]["combat_state"]["hand"][i]
        assert card["is_playable"] and card["id"] == (
            "Outmaneuver" if k < 734 else "Survivor"
        )
    original = survey.read(audit.HERE / "GUARDIAN_AUDIT.json")
    stats = levels(a)
    assert stats["boss"]["different"] == {} and stats["endpoint"]["different"] == {}
    assert stats["pre-action"]["different"] == {"map_xy": 1}
    # Each differing non-decision query settles before the next archived choice.
    query = []
    for i, r in enumerate(a["records"]):
        if r["mode"] != "original status query" or not r["differences"]:
            continue
        next_decision = next(
            row
            for row in a["records"][i + 1 :]
            if row["mode"] not in ("original status query", "original confirmation")
        )
        assert not (r["differences"].keys() & next_decision["differences"].keys())
        query.append(
            dict(
                seq=r["sequence"],
                fields=list(r["differences"]),
                next_decision=next_decision["sequence"],
            )
        )
    forks = [
        branch(k, i, "energy" if k < 734 else "discard") for k, i in MISSING.items()
    ]
    forks += [branch(729, 70, "upgrade"), branch(729, 105, "throw")]
    second = routes.run(candidate, CASES[1])
    survey.write(HERE / "SLIME_ROUTE.json", second)
    b = audit.audit(candidate, second, CASES[1])
    survey.write(HERE / "SLIME_AUDIT.json", b)
    return dict(
        signature=rr["signature"],
        guardian=stats,
        guardian_total=[a["compared"], a["differences"]],
        before=levels(original),
        all_impacted_decisions=forks,
        transient_queries=query,
        retail_rules=original_rules(),
        corner_cases=dict(
            guardian_end_move=[
                raw[i]["raw"]["game_state"]["combat_state"]["monsters"][0]["move_id"]
                for i in (887, 888)
            ]
        ),
        second=dict(
            steps=len(second["actions"]),
            boss=len(second["boss_actions"]),
            end=second["terminal"],
            stop=second["stop"],
            coverage=levels(b),
        ),
        sources={p.name: survey.sha(p) for p in HERE.glob("*.py")},
    )


if __name__ == "__main__":
    result = run()
    survey.write(HERE / "RESULT.json", result)
    print(result["guardian"], result["second"]["steps"])
