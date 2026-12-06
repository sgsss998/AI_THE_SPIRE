"""Check newly available combat inputs on recorded seeds, including original two-channel receipts."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round6.reference import write
from .. import combat_and_opening as candidate, orb_cards as old
from ..death_family import verify as family_checks
from ..triage import rows, RUNS
from .session import GAP, PARTIAL

HERE = Path(__file__).resolve().parent
GAPS = {GAP,PARTIAL}


def sample(record):
    engines = [m.make_engine() for m in (old,candidate)]
    sessions = [m.make_session(e) for m,e in zip((old,candidate),engines,strict=True)]
    frames = [s.reset(record["seed"]) for s in sessions]
    found = []
    for j, action in enumerate(record["actions"]):
        a,b = frames
        if GAPS.intersection(a.action_gaps):
            before = [i for i,x in enumerate(a.supported_actions) if x]
            after = [i for i,x in enumerate(b.supported_actions) if x]
            v = b.state.vector
            dead = [k for k in range(5) if v[993+52*k] and v[994+52*k]==0]
            assert set(before).issubset(after) and a.state.vector==v and dead
            assert all(not ((10<=i<60 and i//10-1 in dead) or (75<=i<100 and (i-75)//5 in dead)) for i in after)
            found.append(dict(index=j,kind=a.action_gaps[0],dead=dead,earlier=before,now=after,
                              complete=b.policy_mask==b.supported_actions and not b.action_gaps))
        if not all(f.supported_actions[action] for f in frames):
            break
        frames = [family_checks.step(s,f,action) for s,f in zip(sessions,frames,strict=True)]
    return dict(seed=record["seed"],turns=found,inputs_replayed=j+1)


def main():
    cohort = [r for _,r in rows(RUNS/"discovery-300-v29") if GAPS.intersection(r["action_gap_counts"])]
    with ProcessPoolExecutor(2) as pool:
        results = list(pool.map(sample,cohort,chunksize=2))
    points = [x for row in results for x in row["turns"]]
    real = _local_dependencies(family_checks.real,candidate=candidate)
    native = [real(seed) for seed in (10,18,19)]
    cases = {}
    by_seed = {r["seed"]:r for r in cohort}
    for game in results:
        for point in game["turns"]:
            if not point["complete"]:
                continue
            for action in set(point["now"])-set(point["earlier"]):
                family = ("card" if action<10 else "targeted_card" if action<60 else
                          "potion" if action<75 else "targeted_potion" if action<100 else "discard")
                if family in cases:
                    continue
                rec = by_seed[game["seed"]]
                e,s,f = family_checks.to(candidate,game["seed"],rec["actions"][:point["index"]])
                b = family_checks.step(s,f,action)
                assert b.frame_id!=f.frame_id and b.engine_steps==f.engine_steps+1
                cases[family] = dict(seed=game["seed"],index=point["index"],action=action,
                                     before=f.state.vector[:6],after=b.state.vector[:6],destination=b.page)
    assert points and all(n["before"]["complete_native_action_set"] for n in native)
    write(HERE/"RESULT.json",dict(development_games=len(cohort),pages=len(points),checked=sum(x["complete"] for x in points),
          by_kind=dict(Counter(x["kind"] for x in points)),new_inputs=cases,original=native,cases=results))
    print(len(cohort),len(points),sum(x["complete"] for x in points),list(cases),len(native))


if __name__=="__main__":
    main()
