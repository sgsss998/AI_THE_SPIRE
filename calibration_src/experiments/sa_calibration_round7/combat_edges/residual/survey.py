"""Stratified, held-apart set of later discovery shards and all deep/boss death-only stalls."""
from pathlib import Path
import gzip, json
from collections import Counter
from .. import survey, candidate

HERE = Path(__file__).resolve().parent


def select():
    root = HERE.parents[1] / "runs/discovery-r6"
    fixed = {r["seed"] for r in survey.read(HERE.parent / "CASES.json")["rows"]}
    picked = {}
    files = {}
    eligible = Counter()
    scanned = []
    for shard in range(46):
        p = root / f"shard-{shard:04d}.jsonl.gz"
        count = 0
        scanned.append(p.name)
        for line in gzip.open(p):
            row = json.loads(line)
            if row["cause"] != ["death_boundary_unknown"] or row["seed"] in fixed:
                continue
            key = row["stop"]["after"]["scene"]
            eligible[key] += 1
            deep = not key.startswith("act1/") or "/BOSS/" in key
            if not deep and (shard % 4 != 3 or count >= 8):
                continue
            count += not deep
            files[p.name] = files.get(p.name) or survey.sha(p)
            picked[row["seed"]] = dict(
                seed=row["seed"],
                strategy=row["strategy"],
                actions=row["actions"],
                scene=key,
                origin=p.name,
            )
    return dict(
        rows=list(picked.values()),
        eligible=dict(eligible),
        scanned=scanned,
        sources=files,
    )


if __name__ == "__main__":
    m = select()
    survey.write(HERE / "CASES.json", m)
    out = survey.survey(candidate.__name__, m)
    survey.write(HERE / "SURVEY.json", out)
    print(len(m["rows"]), out["types"], out["tags"])
