"""Record signed Mac decision frames for the eight Dot routes with different actions."""
import argparse
import gzip
import importlib
import json
from pathlib import Path

from audit_dot81 import RECEIPT_DIR, load_routes, read_json
from preflight import verified_bytes
from trace_difference import compare, decode_frames, encode_frames, observations, record

EDITION = "experiments.sa_calibration_round7.development_pairs.registered_wing_and_split.edition"


def compare_replay(runtime, signature, receipt, routes):
    """Keep the Mac actions fixed while looking for the first public difference."""
    from experiments.sa_calibration_round7 import episode
    from experiments.sa_calibration_round7.development_pairs.following_combat.capture import replay, step

    published = read_json(RECEIPT_DIR / "MAC_FRAMES.json")
    if published["signature"] != receipt["mac_signature"]:
        raise ValueError("Wrong Mac reference edition")
    inputs = {case["index"]: case["first_different_input"] for case in receipt["cases"]}
    results = []
    for case in published["cases"]:
        index = case["index"]
        job, row = routes[index]
        path = RECEIPT_DIR / case["path"]
        verified_bytes(path, case["archive_sha256"])
        _, session, frame = replay(runtime, job, [])
        first_difference = None
        checked = 0
        with gzip.open(path, "rb") as stream:
            for offset, baseline in enumerate(decode_frames(stream)):
                action = row["actions"][offset] if offset < len(row["actions"]) else None
                if baseline["action"] != action:
                    raise ValueError(f"Mac witness action differs at {index}/{offset}")
                found = compare(baseline, record(frame, action, episode))
                checked += 1
                if found:
                    first_difference = {"inputs_applied": offset, "next_mac_action": action, "fields": found}
                    break
                if action is not None:
                    frame = step(session, frame, action)
        if first_difference is None and checked != len(row["actions"]) + 1:
            raise ValueError(f"Truncated Mac witness for {index}")
        results.append({
            "index": index, "frames_checked": checked, "first_public_difference": first_difference,
            "first_reported_policy_divergence": inputs[index], "mac_witness_sha256": case["archive_sha256"],
        })
    return {"runtime_signature": signature, "mac_signature": published["signature"], "results": results}


def compare_alternatives(runtime, signature, receipt, routes):
    """Execute both reported choices from the one common Mac frame."""
    from experiments.sa_calibration_round7 import episode
    from experiments.sa_calibration_round7.development_pairs.following_combat.capture import replay, step

    cases = read_json(RECEIPT_DIR / "MAC_FRAMES.json")["cases"]
    reference = {case["index"]: case["before"] for case in cases}
    results = []
    for case in receipt["cases"]:
        index = case["index"]
        job, route = routes[index]
        previous_inputs = case["first_different_input"] - 1
        outcomes = {}
        for label in ("mac_action", "linux_action"):
            action = case[label]
            _, session, before = replay(runtime, job, route["actions"][:previous_inputs])
            if episode.fingerprint(before).hex() != reference[index] or not before.supported_actions[action]:
                raise ValueError(f"Changed branch point at {index}/{previous_inputs}")
            after = record(step(session, before, action), None, episode)
            outcomes[label] = {
                "action": action, "state_and_actions_sha256": after["frame"], "page": after["page"],
                "supported": after["supported"], "done": after["done"],
            }
        results.append({"index": index, "after_common_inputs": previous_inputs, "before": reference[index], "outcomes": outcomes})
    return {"runtime": "Mac", "signature": signature, "cases": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new witness directory, or a new JSON file with --compare")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--compare", action="store_true", help="replay the archived Mac inputs against a specified runtime")
    mode.add_argument("--compare-alternatives", action="store_true", help="on Mac, check both choices at the reported branch point")
    parser.add_argument("--entry", default=EDITION, help="runtime module")
    options = parser.parse_args()
    receipt = read_json(RECEIPT_DIR / "RECEIPT.json")
    runtime = importlib.import_module(options.entry)
    signature = runtime.interface_signature().state_sha256
    wanted = {case["index"] for case in receipt["cases"]}
    routes = {
        item["index"]: (identity["job"], row)
        for item, identity, row in load_routes(receipt["mac_signature"]) if item["index"] in wanted
    }
    if set(routes) != wanted:
        raise ValueError("A registered Mac route is missing")
    if options.compare:
        if signature not in (receipt["mac_signature"], receipt["linux_signature"]):
            raise ValueError("This runtime differs from the registered Mac and Linux editions")
        result = compare_replay(runtime, signature, receipt, routes)
        with options.output.open("x") as file:
            file.write(json.dumps(result, indent=2) + "\n")
        return
    if signature != receipt["mac_signature"]:
        raise ValueError("The runtime does not reproduce the signed Mac edition")
    if options.compare_alternatives:
        result = compare_alternatives(runtime, signature, receipt, routes)
        with options.output.open("x") as file:
            file.write(json.dumps(result, indent=2) + "\n")
        return
    options.output.mkdir(parents=True)
    for index, (job, row) in sorted(routes.items()):
        path = options.output / f"{index:04}.jsonl.gz"
        # Materialize the generator so it checks the archived full-trajectory digest
        # before any file for this game is published.
        frames = list(observations(runtime, job, row))
        with path.open("xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as stream:
            encode_frames(stream, frames)
        print(json.dumps({"index": index, "frames": len(frames), "trace": row["trace_sha256"]}), flush=True)


if __name__ == "__main__":
    main()
