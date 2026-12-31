"""Cross-check the published Dot receipt against the same 81 archived Mac inputs."""
import argparse
from collections import Counter
import gzip
import json
import re
from pathlib import Path

from audit_cohort import first_issue, flags
from preflight import DATA, require, verified_bytes


RECEIPT_DIR = DATA / "dot_20261204"
COHORT_DIR = DATA / "development_pairs" / "registered_wing_and_split"


def read_json(path):
    return json.loads(path.read_bytes())


def archive(signature):
    audit = read_json(COHORT_DIR / "AUDIT_367.json")
    require(audit["signature"] == signature, "Mac edition differs from the handoff")
    directory = COHORT_DIR / "cohort" / signature / audit["runner"]
    manifest = json.loads(verified_bytes(directory / "RESULT_0_of_1.json", audit["report_sha256"]))
    require(manifest["signature"] == signature and manifest["source_manifest"] == audit["source_manifest"],
            "Mac runner identities differ")
    require(len({row["index"] for row in manifest["rows"]}) == len(manifest["rows"]) == audit["unique_jobs"] == 367,
            "Mac cohort must contain 367 unique registered games")
    return directory, manifest


def load_routes(signature):
    directory, manifest = archive(signature)
    for entry in manifest["rows"]:
        if not entry["flags"]:
            continue
        index = entry["index"]
        path = directory / "routes" / f"{index:04}.json.gz"
        route = json.loads(gzip.decompress(verified_bytes(path, entry["record"])))
        identity, row = route["identity"], route["row"]
        job = identity["job"]
        require(identity["signature"] == signature and identity["manifest"] == manifest["source_manifest"]
                and job["index"] == index and job["strategy"] == entry["strategy"] == row["strategy"]
                and job["seed"] == entry["seed"] == row["seed"]
                and job["process_rng"]["initial_words"] == row["process_rng"]["process_initial_words"]
                and row["trace_sha256"] == row["determinism"]["repeat_trace_sha256"] == entry["trace"]
                and row["engine_floor"] == entry["floor"] and len(row["actions"]) == entry["decisions"]
                and row["reason"] == entry["end"] and flags(row) == entry["flags"], f"Changed Mac route {index}")
        yield entry, identity, row


def audit(receipt):
    different = {case["index"]: case for case in receipt["cases"]}
    reported = receipt["linux_reported"]
    require(len(different) == len(receipt["cases"]) == reported["different_paths"], "Duplicate or absent Linux differences")
    counts, planned_actions = Counter(), 0
    cases, queue = [], []
    for entry, identity, row in load_routes(receipt["mac_signature"]):
        index = entry["index"]
        counts[row["reason"]] += 1
        planned_actions += len(row["actions"])
        if index in different:
            candidate = different[index]
            step = candidate["first_different_input"]
            require(1 <= step <= min(len(row["actions"]), candidate["linux_steps"])
                    and row["actions"][step - 1] == candidate["mac_action"]
                    and candidate["mac_action"] != candidate["linux_action"]
                    and candidate["mac_steps"] == len(row["actions"])
                    and re.fullmatch(r"[0-9a-f]{64}", candidate["linux_gzip_sha256"]),
                    f"Reported first action difference contradicts Mac route {index}")
            planned_actions += candidate["linux_steps"] - len(row["actions"])
            cases.append({**candidate, "seed": row["seed"], "strategy": row["strategy"],
                          "mac_floor": row["engine_floor"], "mac_end": row["reason"], "mac_route_sha256": entry["record"]})
        issue = first_issue(row)
        if issue and {"menu: death_boundary_unknown", "end: death_boundary_unknown"} <= set(issue[1]):
            queue.append({"index": index, "seed": row["seed"], "floor": row["engine_floor"], "input": issue[0],
                          "action": row["actions"][issue[0] - 1], "mac_route_sha256": entry["record"]})
    total = counts.total()
    require(total == reported["runs"] == reported["repeat_matches"]
            and dict(counts) == reported["outcomes"] and planned_actions == reported["actions"]
            and total - len(cases) == reported["matching_paths_and_summary"] and len(cases) == len(different),
            "Reported totals do not reconcile with the archived Mac cohort")
    return {
        "source": receipt["source"], "baseline_commit": receipt["baseline_commit"],
        "mac_signature": receipt["mac_signature"], "linux_signature_reported": receipt["linux_signature"],
        "linux_archive_sha256_reported": receipt["linux_archive_sha256"],
        "mac_routes_digest_checked": total, "mac_outcomes": dict(sorted(counts.items())),
        "linux_action_total_from_reported_route_lengths": planned_actions,
        "linux_paths_reported_matching": reported["matching_paths_and_summary"],
        "linux_raw_archive_reviewed": False, "same_actions_cross_platform_verified": [],
        "different_paths": sorted(cases, key=lambda x: x["index"]),
        "death_boundary_first_stop": sorted(queue, key=lambda x: x["input"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, default=RECEIPT_DIR / "RECEIPT.json")
    args = parser.parse_args()
    print(json.dumps(audit(read_json(args.receipt)), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
