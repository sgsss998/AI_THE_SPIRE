"""Verify controlled boss victories against each receipt, and natural replay identities."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(folder):
    counts = []
    signatures = set()
    comparisons = 0
    for index, gold, finisher in ((5608, 71, "play 1"), (8274, 76, "end")):
        source = folder / f"INPUT_{index}.json"
        data = read(source)
        route_path = folder / f"ROUTE_{index}.json.gz"
        replay = json.loads(gzip.decompress(route_path.read_bytes()))
        natural = read(folder / f"NATURAL_{index}.json")
        assert digest(route_path) == natural["route"]
        assert replay["determinism"]["matched"] and replay["determinism"]["repeat_trace_sha256"] == replay["trace_sha256"]
        assert replay["actions"][:natural["old_stop"]] == data["inputs"]
        assert natural["steps"] == len(replay["actions"]) > natural["old_stop"]
        assert replay["seed"] == data["job"]["seed"] and replay["strategy"] == data["job"]["strategy"]
        assert replay["process_rng"]["process_initial_words"] == data["job"]["process_rng"]["initial_words"]
        signatures.add(natural["signature"])
        for branch in ("pick", "leave"):
            proof = folder / f"ORIGINAL_{index}_{branch}.json"
            original = read(proof)
            paired = read(folder / f"PAIRED_{index}_{branch}.json")
            assert original["status"] == "settled" and original["errors"] == []
            assert original["source"] == "880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b"
            assert original["event"][-1]["cmd"] == finisher
            assert paired["original_sha256"] == digest(proof) and original["input"] == digest(source)
            assert paired["signature"] == natural["signature"] and paired["matched"] and paired["first"] is None
            assert all(x["original"] == x["observed"] and x["same"] for x in paired["checks"])
            rows = original["rows"]
            assert [r["reward_type"] for r in rows[0]["rewards"]] == ["GOLD","CARD"]
            assert rows[0]["rewards"][0]["gold"] == gold and rows[-1]["screen"] == "CHEST" and rows[-1]["floor"] == 17
            assert "open" in rows[-1]["options"]
            delta = (gold, 1) if branch == "pick" else (0, 0)
            assert (rows[-1]["gold"] - rows[0]["gold"], len(rows[-1]["deck"]) - len(rows[0]["deck"])) == delta
            comparisons += len(paired["checks"])
        counts.append({k: natural[k] for k in ("index","old_stop","end","floor","steps","incomplete","gaps")})
    assert len(signatures) == 1
    return dict(signature=signatures.pop(), controlled_original_wins=4, paired_comparisons=comparisons, cases=counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", type=Path, default=Path(__file__).resolve().parent)
    print(json.dumps(run(parser.parse_args().evidence), indent=2))
