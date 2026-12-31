"""Verify the published R7 development artifacts and export the original 367 jobs."""

import argparse
import gzip
import hashlib
import json
import os
import tempfile
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "docs/calibration/r7"
RUN = DATA / "runs/development-joint-rewards-10000"
BASE = ROOT / "calibration_src/experiments/compact_frontier193/SETTLED_INTERFACE.json"
BASE_SHA = "9a650e17d43c962852cadbf05bdef75681294884e11a2732193d1108842d2844"
MANIFEST_SHA = "398fdd7b2619bd56eb14e3fb6cb3fb82a1ad54d957ac9a8681ae2c266e272b03"
CENSUS_SHA = "2318b6861740c43fc5aad946458e4ca1486ec8db04a2c2b861827baefc325837"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verified_bytes(path, expected):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, f"SHA-256 mismatch: {path}")
    return data


def inspect():
    verified_bytes(BASE, BASE_SHA)
    census = json.loads(verified_bytes(DATA / "development_pairs/development_census/CENSUS_10000.json", CENSUS_SHA))
    manifest = json.loads(verified_bytes(RUN / "manifest.json", MANIFEST_SHA))
    result = json.loads(verified_bytes(RUN / "RESULT.json", census["complete_source_result"]))
    require(result["manifest_sha256"] == census["source_manifest"] == MANIFEST_SHA, "Manifest link mismatch")
    jobs = manifest["jobs"]
    require(len(jobs) == result["completed"] == census["scope"] == 10000, "Wrong source run size")
    shard_names = [f"shard-{i:04d}.jsonl.gz" for i in range(100)]
    require(sorted(result["shards"]) == shard_names and result["shards"] == census["shards"], "Shard list mismatch")
    require(sorted(p.name for p in RUN.glob("shard-*.jsonl.gz")) == shard_names, "Checkout shard list mismatch")

    cases = []
    outcomes = Counter()
    hard_stops = 0
    for shard_index, name in enumerate(shard_names):
        archive = verified_bytes(RUN / name, result["shards"][name])
        lines = gzip.decompress(archive).splitlines()
        require(len(lines) == 100, f"Wrong row count in {name}")
        for offset, line in enumerate(lines):
            index = shard_index * 100 + offset
            job = jobs[index]
            row = json.loads(line)
            rng = job["process_rng"]
            source = row["process_rng"]
            require(job["index"] == index and job["seed"] == row["seed"] == source["game_seed"]
                    and job["strategy"] == row["strategy"], f"Input mismatch for job {index}")
            require(rng["initial_words"] == source["process_initial_words"] and rng["source"] == source["source"]
                    and rng["shop_pitch"] == source["audible_purchase"], f"Process RNG mismatch for job {index}")
            reason = row["reason"]
            outcomes[reason] += 1
            hard_stop = reason not in ("win", "loss")
            if hard_stop or row["first_partial"] or row["first_semantic"] or not row["determinism"]["matched"]:
                hard_stops += int(hard_stop)
                cases.append({
                    **job, "source_shard": name, "source_row_zero_based": offset,
                    "old_reason": reason, "old_trace_sha256": row["trace_sha256"],
                    "old_process_sha256": row["audited_process_sha256"],
                    "first_partial_step": row["first_partial"]["step"] if row["first_partial"] else None,
                    "first_semantic_step": row["first_semantic"]["step"] if row["first_semantic"] else None,
                })

    require(dict(outcomes) == census["outcomes"] == result["outcomes"], "Source outcome counts mismatch")
    require([c["index"] for c in cases] == census["indices"], "Recomputed flagged indices differ from census")
    require(len(cases) == census["unique_flagged"] == 367 and hard_stops == 212, "Unexpected flagged population")
    return {
        "kind": "R7 archived development inputs for later replay",
        "real_game_runs": 0, "simulator_replays": 0,
        "source_manifest_sha256": MANIFEST_SHA, "source_census_sha256": CENSUS_SHA,
        "historical_base_interface_file_sha256": BASE_SHA,
        "source_edition_signature": census["signature"], "original_step_cap": manifest["cap"],
        "verified_shards": len(shard_names), "verified_rows": len(jobs), "flagged_count": len(cases),
        "old_hard_stops": hard_stops, "old_natural_end_with_issue": len(cases) - hard_stops,
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True, help="write 367-inputs.json here")
    directory = parser.parse_args().output_dir
    report = inspect()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "367-inputs.json"
    with tempfile.NamedTemporaryFile(dir=directory, delete=False, mode="w", encoding="utf-8") as work:
        staging = Path(work.name)
    try:
        staging.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        os.replace(staging, target)
    finally:
        staging.unlink(missing_ok=True)
    print(f"Verified 100 shards / 10,000 rows. Exported 367 jobs (212 hard stops, 155 ended with issues). "
          f"Real-game runs: 0. Simulator replays: 0. Output: {target}")


if __name__ == "__main__":
    main()
