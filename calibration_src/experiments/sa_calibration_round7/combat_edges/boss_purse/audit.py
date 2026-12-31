"""Count independently comparable public field groups at each original decision or acknowledgment."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
from silent_env.observation import schema
from experiments.sa_calibration_round2.boss.verify_opening import CASES, read_case
from experiments.sa_calibration_round2.diagnostic_slime.probe import powers
from experiments.sa_calibration_round7.death_family.verify import deep, step
from experiments.sa_calibration_round7.shop.verify import boss_entry
from .. import survey
from . import candidate, expanded

HERE = Path(__file__).resolve().parent


def resolve(game, frame, engine):
    v = frame.state.vector
    b = engine._source._backend
    s = game["screen_type"]
    cb = game.get("combat_state")
    native = deep.native(game)
    model = deep.model(frame, engine)

    def relics(g):
        for x in g:
            if x[0] == "ancientteaset" and v[3121]:
                x[1] = -2
        return g

    model["relics"] = relics(model["relics"])
    native["keys"] = [
        game["public_run_keys"][k] for k in ("ruby", "emerald", "sapphire")
    ]
    native["terminal"] = s == "GAME_OVER"
    model["terminal"] = frame.done
    native["won"] = bool(s == "GAME_OVER" and game["screen_state"].get("victory"))
    model["won"] = engine._source._env.won
    if s == "GAME_OVER" and frame.done:
        native["page"] = model["page"] = "GAME_OVER"
    if cb and v[7]:
        for name, base in [("draw", 1313), ("discard", 1441), ("exhaust", 1569)]:
            model[name + "_multiset"] = sorted(
                [b.CARD_IDS[int(v[i]) - 1], int(v[i + 1])]
                for i in range(base, base + 128, 2)
                if v[i]
            )
        mons = cb["monsters"]
        slots = [i for i in range(993, 1253, 52) if v[i]]
        native["incoming"] = [
            [m["move_adjusted_damage"], m["move_hits"]]
            if str(m["intent"]).startswith("ATTACK")
            and m["current_hp"] > 0
            and not m.get("is_gone")
            else [0, 0]
            for m in mons
        ]
        model["incoming"] = [[int(v[i + 8]), int(v[i + 9])] for i in slots]
        native.pop("enemy_powers")
        pp = powers(cb["player"]["powers"], v, 898, "player")
        native["all_player_powers"] = pp["original"]
        model["all_player_powers"] = pp["model"]
        for label, want in [
            ("all_living_monster_powers", True),
            ("corpse_powers", False),
        ]:
            native[label] = []
            model[label] = []
            for j, m in enumerate(mons):
                if (m["current_hp"] > 0 and not m.get("is_gone")) != want:
                    continue
                if j >= len(slots):
                    native[label].append({x["id"]: x["amount"] for x in m["powers"]})
                    continue
                pp = powers(m["powers"], v, slots[j], "monsters")
                native[label].append(pp["original"])
                model[label].append(pp["model"])
        if s == "NONE" and not frame.done:
            playable = []
            for j, c in enumerate(cb["hand"]):
                if c["is_playable"]:
                    if c["has_target"]:
                        playable.extend(
                            (t + 1) * 10 + j
                            for t, m in enumerate(mons)
                            if m["current_hp"] > 0
                            and not m.get("is_gone")
                            and not m.get("half_dead")
                        )
                    else:
                        playable.append(j)
            native["playable_card_target_pairs"] = sorted(playable)
            model["playable_card_target_pairs"] = [
                a for a in deep.allowed(frame) if a < 60
            ]
    if s == "COMBAT_REWARD":
        native["rewards"] = []
        for x in game["screen_state"]["rewards"]:
            k = x["reward_type"]
            value = (
                x.get("gold")
                if k in ("GOLD", "STOLEN_GOLD")
                else deep.norm(x["potion"]["id"])
                if k == "POTION"
                else deep.norm(x["relic"]["id"])
                if k == "RELIC"
                else deep.norm(x["link"]["id"])
                if k == "SAPPHIRE_KEY"
                else None
            )
            native["rewards"].append([k, value])
    if s == "MAP":
        current = game["screen_state"].get("current_node")
        native["next_x"] = [n["x"] for n in game["screen_state"]["next_nodes"]]
        if current:
            native["map_xy"] = [current["x"], current["y"]]
        if game["screen_state"]["boss_available"] and boss_entry(
            frame, engine, {"raw": {"game_state": game}}
        ):
            native["next_x"] = model["next_x"] = ["named boss " + game["act_boss"]]
    return native, {k: model.get(k) for k in native}


def audit(runtime, route, case):
    path, seed, _ = case
    raw, requests = read_case(path, seed)
    e = runtime.make_engine()
    s = runtime.make_session(e)
    f = s.reset(seed, ascension=20, final_act=True)
    records = []
    counts = Counter()
    diffcounts = Counter()
    steps = {r["seq"]: r for r in route["receipts"]}
    acks = {r["seq"] for r in route["confirmation_bridges"]}
    selected = set(steps) | acks
    if route["terminal"]:
        selected.add(route["terminal"]["seq"])
    if route["stop"]:
        selected.add(route["stop"]["seq"])
    if route['signature']!=runtime.interface_signature().state_sha256:
        raise ValueError('Archived actions were recorded under a different interface')
    endpoint=max(selected)
    for k in sorted(i for i in raw if i<=endpoint):
        g = raw[k]["raw"]["game_state"]
        n, m = resolve(g, f, e)
        diff = {
            name: dict(original=value, model=m.get(name))
            for name, value in n.items()
            if value != m.get(name)
        }
        counts.update(n.keys())
        diffcounts.update(diff.keys())
        enc = lambda x: sha256(
            json.dumps(x, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest()
        records.append(
            dict(
                sequence=k,
                floor=g["floor"],
                room=g["room_type"],
                screen=g["screen_type"],
                terminal=f.done,
                source=raw[k]["raw_hash"],
                mode="original confirmation"
                if k in acks
                else "pre-action"
                if k in steps
                else "endpoint" if k==endpoint else "original status query",
                compared=list(n),
                original=enc(n),
                model=enc(m),
                differences=diff,
            )
        )
        if k in steps:
            f = step(s, f, steps[k]["aid"])
    return dict(
        signature=runtime.interface_signature().state_sha256,
        seed=seed,
        frames=len(records),
        group_counts=dict(counts),
        group_differences=dict(diffcounts),
        compared=sum(counts.values()),
        differences=sum(diffcounts.values()),
        records=records,
    )


if __name__ == "__main__":
    r = survey.read(HERE / "ROUTES.json")[0]
    q = audit(candidate, r, CASES[0])
    survey.write(HERE / "GUARDIAN_AUDIT.json", q)
    print(q["frames"], q["compared"], q["group_differences"])
    r = survey.read(HERE / "SLIME_EXTENDED.json")
    q = audit(expanded, r, CASES[1])
    survey.write(HERE / "SLIME_AUDIT.json", q)
    print(q["frames"], q["compared"], q["group_differences"])
