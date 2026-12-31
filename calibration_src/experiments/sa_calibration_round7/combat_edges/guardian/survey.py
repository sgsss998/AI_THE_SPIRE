from pathlib import Path
from experiments.sa_calibration_round2.boss.verify_opening import CASES, read_case
from experiments.sa_calibration_round7.death_family.verify import deep, step
from .. import survey
from ..boss_purse import candidate
from ..boss_purse.audit import HERE as SOURCE

HERE = Path(__file__).resolve().parent


def slice_run():
    rr = survey.read(SOURCE / "ROUTES.json")[0]
    steps = {r["seq"]: r["aid"] for r in rr["receipts"]}
    raw, requests = read_case(*CASES[0][:2])
    e = candidate.make_engine()
    s = candidate.make_session(e)
    f = s.reset(rr["seed"])
    out = []
    for k, row in sorted(raw.items()):
        g = row["raw"]["game_state"]
        cb = g.get("combat_state")
        if cb and (g["floor"] in (3, 4, 8) or k >= 886):
            p = survey.backing(s)
            src = p._source
            ms = cb["monsters"]
            core = deep.model(f, e)
            fraw = e._source._current
            out.append(
                dict(
                    seq=k,
                    floor=g["floor"],
                    round=cb["turn"],
                    cmd=requests[k]["command"],
                    input=k in steps,
                    monotonic=row["received_monotonic"],
                    hp=g["current_hp"],
                    block=cb["player"]["block"],
                    retail=[
                        {
                            x: m.get(x)
                            for x in (
                                "id",
                                "current_hp",
                                "is_dying",
                                "is_dead",
                                "powers",
                                "intent",
                                "move_adjusted_damage",
                                "move_hits",
                            )
                        }
                        for m in ms
                    ],
                    S=[
                        list(f.state.vector[i : i + 52])
                        for i in range(993, 1253, 52)
                        if f.state.vector[i]
                    ],
                    A=deep.allowed(f),
                    source=deep.allowed(src),
                    source_gaps=src.action_gaps,
                    top_gaps=f.action_gaps,
                    phase=p.phase.value if hasattr(p.phase, "value") else p.phase,
                    raw=[
                        (b.policy_id, b.simulator_id, b.operation)
                        for b in fraw.bindings
                    ],
                    w=p._backing._source._env.steps,
                )
            )
        if k in steps:
            f = step(s, f, steps[k])
    return out


if __name__ == "__main__":
    out = slice_run()
    survey.write(HERE / "WITNESS.json", out)
    print(
        [
            (r["seq"], r["A"], r["source"], r["phase"], r["source_gaps"], r["top_gaps"])
            for r in out
            if r["seq"] in (729, 735, 887, 888)
        ]
    )
