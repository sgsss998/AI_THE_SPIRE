"""Replay timestamped original inputs without a Boss-action limit; return the first mismatch."""
from types import SimpleNamespace
from experiments.sa_calibration_round1.fidelity.boss import check as prior
from experiments.sa_calibration_round2.boss.verify_opening import (
    CASES,
    receipt,
    read_case,
)
from experiments.sa_calibration_round7.shop.verify import boss_entry
from experiments.sa_calibration_round7.death_family.verify import step, deep
from experiments.sa_calibration_round7.episode import snapshot
from ..residual.boss_prefix import current_map_alignment


def align(packet, f, e, s):
    # A Boss icon has no outgoing ordinary column. Verify its named live binding separately.
    columns = s.route_columns(frame_id=f.frame_id)
    boss = None
    if columns is None:
        boss = boss_entry(f, e, packet)
        if not boss:
            return {"differences": {"routes": "no ordinary exit or named boss"}}
        s = SimpleNamespace(route_columns=lambda **k: [])
    d = current_map_alignment(packet["raw"], f, e, s)
    d["bound_boss"] = boss
    return d


def map_reward(game, f, e, request):
    aid = request["action_id"]
    command = request["command"]
    if not command.startswith("choose ") or game["screen_type"] not in (
        "COMBAT_REWARD",
        "CARD_REWARD",
    ):
        return aid
    slot = int(command.split()[1])
    v = f.state.vector
    backend = e._source._backend
    opts = [
        (110 + j, tuple(map(int, v[i : i + 6])))
        for j, i in enumerate(range(322, 706, 6))
        if v[i] and 110 + j < 170
    ]
    if game["screen_type"] == "CARD_REWARD":
        wanted = game["screen_state"]["cards"][slot]
        # Use the displayed occurrence when multiple card faces happen to be identical.
        items = [(a, c) for a, c in opts if c[0] == 1]
        if slot >= len(items):
            return None
        a, c = items[slot]
        return (
            a
            if backend.CARD_IDS[c[1] - 1] == wanted["id"] and c[2] == wanted["upgrades"]
            else None
        )
    g = game["screen_state"]["rewards"][slot]
    kind = g["reward_type"]
    if kind in ("GOLD", "STOLEN_GOLD"):
        possible = [
            a for a, c in opts if c[:3] == (4, g["gold"], int(kind == "STOLEN_GOLD"))
        ]
    elif kind == "POTION":
        possible = [
            a
            for a, c in opts
            if c[0] == 3
            and prior.norm(backend.POTION_NAMES[c[1] - 1])
            == prior.norm(g["potion"]["id"])
        ]
    elif kind == "CARD":
        possible = [a for a, c in opts if c[0] == 15]
    elif kind == "RELIC":
        possible = [
            a
            for a, c in opts
            if c[0] == 2
            and prior.norm(backend.RELIC_NAMES[c[1] - 1])
            == prior.norm(g["relic"]["id"])
        ]
    elif kind == "SAPPHIRE_KEY":
        possible = [
            a
            for a, c in opts
            if c[0] == 5
            and c[1] == 2
            and prior.norm(backend.RELIC_NAMES[c[2] - 1]) == prior.norm(g["link"]["id"])
        ]
    else:
        return aid
    return possible[0] if len(possible) == 1 else None


def run(runtime, case):
    p, seed, boss_start = case
    raw, requests = read_case(p, seed)
    e = runtime.make_engine()
    s = runtime.make_session(e)
    f = s.reset(seed, ascension=20, final_act=True)
    core = e._source._env
    actions = []
    checks = []
    confirmations = []
    stop = None
    boss_rows = []
    terminal = None
    for k, request in sorted(requests.items()):
        if request["kind"] == "query":
            continue
        packet = raw[k]
        game = packet["raw"]["game_state"]
        commands = game.get("choice_list", [])
        cmd = request["command"]
        if game["screen_type"] == "GAME_OVER":
            break
        before = prior.public(packet["raw"])
        actual = prior.simulated(f, e)
        diff = {
            key: [val, actual.get(key)]
            for key, val in before.items()
            if val != actual.get(key)
        }
        unique = (
            game["screen_type"] == "REST"
            and game["room_phase"] == "COMPLETE"
            and cmd == "proceed"
            or game["screen_type"] == "EVENT"
            and commands == ["离开"]
            and cmd == "choose 0"
        )
        if (
            set(diff) == {"screen"}
            and unique
            and raw.get(k + 1, {})
            .get("raw", {})
            .get("game_state", {})
            .get("screen_type")
            == "MAP"
            and f.state.vector[6] == 5
        ):
            receipt(p, raw, request, k)
            d = align(raw[k + 1], f, e, s)
            if not d["differences"]:
                confirmations.append(dict(seq=k, next=k + 1, original=cmd, aligned=d))
                continue
            diff.update(d["differences"])
        cb = game.get("combat_state")
        boss = game["room_type"] == "MonsterRoomBoss" and cb and game["current_hp"] > 0
        if boss:
            v = f.state.vector
            native = [
                [m["id"], m["current_hp"], m["max_hp"], m["block"]]
                for m in cb["monsters"]
            ]
            sim = deep.model(f, e)["enemies"]
            norm = [[deep.norm(m[0]), *m[1:]] for m in native]
            if sim != norm:
                diff["enemies"] = [native, sim]
            checks_boss = dict(
                sequence=k,
                turn=cb["turn"],
                hp=game["current_hp"],
                enemies=native,
                hand=before["hand"],
            )
        aid = map_reward(game, f, e, request) if not diff else None
        if (
            diff
            or aid is None
            or aid >= len(f.supported_actions)
            or not f.supported_actions[aid]
        ):
            stop = dict(
                seq=k,
                floor=game["floor"],
                cmd=cmd,
                original=game["screen_state"],
                original_a=request.get("action_id"),
                bound=aid,
                differences=diff,
                model=snapshot(f),
                raw_rewards=[
                    dict(kind=x["kind_name"], slot=x["slot"], values=x["parameters"])
                    for x in e._source._current.choice_metadata.get("choices", ())
                ],
            )
            break
        rec = receipt(p, raw, request, k)
        f = step(s, f, aid)
        actions.append(aid)
        checks.append(
            dict(
                seq=k,
                aid=aid,
                receipt_sha256=rec["receipt_sha256"],
                floor=game["floor"],
                screen=game["screen_type"],
            )
        )
        if boss:
            boss_rows.append(dict(checks_boss, action=aid))
        if f.done or core.done:
            next_game = raw[k + 1]["raw"]["game_state"]
            screen = next_game["screen_type"]
            hp = next_game["current_hp"]
            ok = (
                screen == "GAME_OVER"
                and f.done
                and core.lost
                and not core.won
                and f.state.vector[0] == hp == 0
                and f.state.vector[2] == next_game["gold"]
                and not deep.allowed(f)
            )
            terminal = dict(
                seq=k + 1,
                matched=bool(ok),
                actual_screen=screen,
                hp=hp,
                gold=next_game["gold"],
                model=snapshot(f),
            )
            break
    return dict(
        seed=seed,
        signature=runtime.interface_signature().state_sha256,
        original_sha256={
            k: prior.digest(p / k) for k in ("raw.jsonl", "attempts.jsonl")
        },
        actions=actions,
        receipts=checks,
        confirmation_bridges=confirmations,
        boss_start=boss_start,
        boss_actions=boss_rows,
        terminal=terminal,
        stop=stop,
    )
