from pathlib import Path
from experiments.sa_calibration_round2.boss.verify_opening import (
    CASES,
    read_case,
    receipt,
)
from experiments.sa_calibration_round7.death_family.verify import deep, to, step
from experiments.reward_ui_adapter.adapter import Unsupported
from .. import survey
from . import candidate, session, routes

HERE = Path(__file__).resolve().parent
BASE = survey.read(HERE.parent / "boss_chest/RESULT.json")["routes"]["runs"][0]


def start():
    return to(candidate, BASE["seed"], BASE["route"])


def gold(first):
    e, s, f = start()
    v = f.state.vector
    assert v[2] == 144 and v[322:334] == (4, 60, 1, 0, 0, 1, 4, 19, 0, 0, 0, 1)
    assert (
        deep.allowed(f) == [105, 110, 111, 112, 113, 171]
        and f.policy_mask == f.supported_actions
    )
    g = step(s, f, first)
    amount = 60 if first == 110 else 19
    assert g.state.vector[2] == 144 + amount and g.state.vector[322:328] == (
        4,
        79 - amount,
        int(first == 111),
        0,
        0,
        1,
    )
    h = step(s, g, 110)
    assert h.state.vector[2] == 223
    assert (
        len([i for i in range(322, 706, 6) if h.state.vector[i] == 4]) == 0
        and v[3:26] == h.state.vector[3:26]
    )
    return dict(
        first=first,
        wallets=[int(x.state.vector[2]) for x in (f, g, h)],
        remaining_gold=list(g.state.vector[322:328]),
    )


def diverge(aid):
    e, s, f = start()
    v = f.state.vector
    g = step(s, f, aid)
    w = g.state.vector
    assert v[2] == w[2] == 144 and w[32:38] == v[32:38]
    if aid == 105:
        assert w[17:19] == (0, 0) and w[322:334] == v[322:334]
    elif aid == 112:
        assert w[17] == v[17] and w[18] == v[335] and w[322:334] == v[322:334]
    elif aid == 113:
        assert g.page == "CARD_REWARD"
        selected = w[323:325]
        h = step(s, g, 110)
        end = 706 + 2 * int(v[22])
        assert (
            h.state.vector[end : end + 2] == selected
            and h.state.vector[2] == 144
            and h.state.vector[322:334] == v[322:334]
        )
    else:
        assert w[6:8] == (5, 0) and w[17:19] == v[17:19]
    return dict(
        action=aid,
        after_page=g.page,
        options=deep.allowed(g),
        potions=list(w[17:19]),
        wallet=int(w[2]),
    )


def wrong_purse():
    e, s, f = start()
    page = e._inner.delegate._reward
    assert type(page) is session.PursePage
    for values in (0, 20, 59, 61):
        try:
            session.Purse(page.provider.raw, values)
        except Unsupported:
            pass
        else:
            raise AssertionError("Unwitnessed purse accepted")
    assert page.provider.raw.peek().base[2] == 144


def run():
    raw, journal = read_case(*CASES[0][:2])
    p, seed, _ = CASES[0]
    captures = [
        receipt(p, raw, journal[i], i) for i in (775, 776, 777, 778, 779, 780, 782)
    ]
    actual = lambda i: raw[i]["raw"]["game_state"]
    assert [actual(i)["gold"] for i in (776, 777, 778)] == [144, 204, 223]
    assert actual(779)["potions"][1]["id"] == "Ancient Potion"
    assert (
        actual(782)["deck"][-1]["id"] == actual(780)["screen_state"]["cards"][0]["id"]
    )
    wrong_purse()
    out = [routes.run(candidate, c) for c in routes.CASES]
    survey.write(HERE / "ROUTES.json", out)
    return dict(
        binding=dict(
            seed=seed,
            returned=60,
            original=actual(776)["screen_state"],
            receipts=captures,
        ),
        gold=[gold(a) for a in (110, 111)],
        branches=[diverge(a) for a in (105, 112, 113, 171)],
        interface=candidate.interface_signature().metadata(),
        routes_sha256=survey.sha(HERE / "ROUTES.json"),
        source_sha256={p.name: survey.sha(p) for p in HERE.glob("*.py")},
    )


if __name__ == "__main__":
    result = run()
    survey.write(HERE / "RESULT.json", result)
