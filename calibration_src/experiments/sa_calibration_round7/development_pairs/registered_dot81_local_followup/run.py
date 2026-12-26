"""Replay only the affected registered cases before scheduling full regression."""
import gzip
import hashlib
import json
from pathlib import Path

from ..registered_wing_and_split import run as baseline
from . import edition


HERE = Path(__file__).resolve().parent

def replay_cases(edition, output, indices):
    signature = edition.interface_signature().state_sha256
    suite = baseline.suite(edition.__name__)
    previous = json.loads((baseline.HERE / "AUDIT_367.json").read_bytes())
    routes = baseline.HERE / "cohort" / previous["signature"] / previous["runner"] / "routes"
    result = []
    for index in indices:
        source = routes / f"{index:04}.json.gz"
        data = json.loads(gzip.decompress(source.read_bytes()))
        old_count = len(data["row"]["actions"])
        job = data["identity"]["job"]
        returned_index, payload = suite.campaign.worker(job, edition.__name__, 2000)
        route = json.loads(payload)
        if returned_index != index or not route["determinism"]["matched"]:
            raise ValueError(f"One or both replays failed to reproduce {index}")
        matched_prefix = route["actions"][:old_count] == data["row"]["actions"]
        proof_path = output / f"ROUTE_{index}.json.gz"
        proof_path.write_bytes(gzip.compress(payload.encode(), mtime=0))
        result.append({
            "index": index, "old_inputs": old_count, "new_inputs": len(route["actions"]),
            "same_original_prefix": matched_prefix, "floor": route["engine_floor"], "end": route["reason"],
            "cause": route["cause"], "first_partial": route["first_partial"], "first_semantic": route["first_semantic"],
            "route_sha256": hashlib.sha256(proof_path.read_bytes()).hexdigest(),
            "old_route_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        })
    (output / "TARGETED.json").write_text(json.dumps({"signature": signature, "results": result}, indent=2) + "\n")
    print([(row["index"], row["new_inputs"], row["end"], row["same_original_prefix"]) for row in result], flush=True)


if __name__ == "__main__":
    replay_cases(edition, HERE, (2651, 9266))
