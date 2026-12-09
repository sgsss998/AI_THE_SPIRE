"""Reproduce the former 223 audit failure and check each original wait type."""
import gzip
from hashlib import sha256
from importlib import import_module
import json

from .. import registered_rules_runner as legacy
from ..following_combat.capture import replay, step
from ..registered_round25_fungus import receipts
from ..registered_wing_and_split import run as signed
from .run import BASELINE, HERE, worker

REPORT = "https://github.com/sgsss998/AI_THE_SPIRE/blob/5579439742a987df8073c8e0a18905c925e46586/docs/calibration/r7/DOT_LINUX_PROGRESS_2026-12-05.md"
REJECTED = (524, 4970)
SPECS = {
    524: ("wait_discard_landing", 64), 4970: ("wait_discard_landing", 110),
    140: ("wait_exhaust_cost_reset", 50), 183: ("wait_exhaust_cost_reset", 86),
    8979: ("wait_escape", 58),
}


def inputs():
    path = signed.harness.base.batch.census.FOLDER / "manifest.json"
    jobs = json.loads(path.read_bytes())["jobs"]
    for i in (524, 4970, 8979):
        yield jobs[i]
    for i, seed, strategy, words in (
        (140, 4630114834837661254, "explore", [1570792848182520820, 1521171106246065575]),
        (183, 4488555439950262461, "survival", [1439455515775800416, 5202198363843483753]),
    ):
        yield dict(index=i, seed=seed, strategy=strategy,
                   process_rng=dict(source="synthetic_process", initial_words=words, shop_pitch=True))


def legacy_rejection(job):
    try:
        legacy.suite(BASELINE).campaign.worker(job, BASELINE, 2000)
    except ValueError as e:
        if str(e) == "Courier source overlapped the escape clock":
            return str(e)
        raise
    raise AssertionError(f"Historical runner did not reproduce the audit rejection at {job['index']}")


def check_boundary(runtime, job, row, receipt):
    offset = receipt["index"]
    engine, session, before = replay(runtime, job, row["actions"][:offset])
    del engine
    assert row["actions"][offset] == 223 and before.supported_actions[223]
    after = step(session, before, 223)
    with runtime.geometry.for_runtime(runtime), runtime.geometry.using(runtime.interface_signature()):
        assert receipts.note(before, 223, after, offset, runtime.geometry) == receipt
        try:
            receipts.note(before, 223, before, offset, runtime.geometry)
        except ValueError:
            return
        raise AssertionError("A wait that does not advance its own timer was accepted")


def main():
    runtime = import_module(BASELINE)
    results = []
    for job in inputs():
        index = job["index"]
        old_error = legacy_rejection(job) if index in REJECTED else None
        got, encoded = worker(job, BASELINE)
        row = json.loads(encoded)
        assert got == index and row["determinism"]["matched"]
        operation, offset = SPECS[index]
        chosen, = [receipt for receipt in row["extended_actions"] if receipt["index"] == offset]
        assert chosen["operation"] == operation and chosen["action"] == 223
        with runtime.geometry.for_runtime(runtime):
            shape = runtime.geometry.describe(runtime.interface_signature())
            signed.verify(row, shape, runtime, job)
        check_boundary(runtime, job, row, chosen)
        if index in REJECTED:
            assert row["reason"] == "loss" and not row["first_partial"] and not row["first_semantic"]
        if index == 524:
            assert len(chosen["remaining"]) == 1
        if index == 4970:
            assert chosen["remaining"] == []
        raw = gzip.compress(encoded.encode(), mtime=0)
        (HERE / f"ROUTE_{index}.json.gz").write_bytes(raw)
        results.append(dict(job=job, steps=len(row["actions"]), floor=row["engine_floor"],
                            ending=row["reason"], first_partial=row["first_partial"],
                            first_semantic=row["first_semantic"], original_audit_error=old_error,
                            checked_wait=chosen, rejected_no_progress=True, route_sha256=sha256(raw).hexdigest()))
        print(index, operation, row["reason"], len(row["actions"]), flush=True)
    out = dict(source=REPORT, signature=runtime.interface_signature().state_sha256, results=results)
    (HERE / "VERIFIED.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
