"""Recheck the original first fault of each registered December 6 representative."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path

from ..registered_contextual_wait_audit.run import BASELINE, worker
from ..registered_wing_and_split import run as signed

HERE = Path(__file__).resolve().parent
EDITION = __package__ + ".edition"


def configured_jobs():
    reports = json.loads((HERE / "INPUTS.json").read_bytes())
    archive = signed.harness.base.batch.census.FOLDER
    original = json.loads((archive / "manifest.json").read_bytes())["jobs"]
    return reports["jobs"] + [{"job": original[i], "first_input": n} for i, n in ((9111, 116), (9266, 66), (2651, 95))]


def play(task):
    spec, name, folder = task
    job = spec["job"]
    index, raw = worker(job, name)
    row = json.loads(raw)
    if index != job["index"] or not row["determinism"]["matched"]:
        raise ValueError(f"Replay failed to reproduce {job['index']}")
    blob = gzip.compress(raw.encode(), mtime=0)
    path = folder / f"ROUTE_{index:04}.json.gz"
    path.write_bytes(blob)
    first = spec["first_input"]
    result = dict(index=index, seed=job["seed"], recorded_boundary=first, inputs=len(row["actions"]),
                  floor=row["engine_floor"], end=row["reason"], cause=row["cause"], exception=row["exception"],
                  first_partial=row["first_partial"], first_semantic=row["first_semantic"], trace=row["trace_sha256"],
                  file=path.name, sha256=sha256(blob).hexdigest())
    print(index, result["inputs"], result["end"], result["cause"], flush=True)
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--edition", default=EDITION)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    name = BASELINE if args.baseline else args.edition
    runtime = import_module(name)
    signature = runtime.interface_signature().state_sha256
    jobs = configured_jobs()
    folder = HERE / "targeted" / signature
    folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(play, ((spec, name, folder) for spec in jobs)))
    prior = HERE / "targeted" / import_module(BASELINE).interface_signature().state_sha256
    if not args.baseline:
        for row in rows:
            old = json.loads(gzip.decompress((prior / row["file"]).read_bytes()))
            now = json.loads(gzip.decompress((folder / row["file"]).read_bytes()))
            head = row["recorded_boundary"]
            row["matches_recorded_prefix"] = now["actions"][:head] == old["actions"][:head]
    (folder / "TARGETED.json").write_text(json.dumps({"signature": signature, "results": rows}, indent=2) + "\n")


if __name__ == "__main__":
    main()
