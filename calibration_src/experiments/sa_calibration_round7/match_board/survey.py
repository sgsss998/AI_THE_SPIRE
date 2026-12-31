"""Capture the actual inventories at the fixed cohort's unhandled matching games."""
from collections import Counter
import gzip
import json
from pathlib import Path

from experiments.sa_calibration_round5.reference import write
from silent_env.observation import schema
from .. import physical_rewards
from ..wall.verify import step

HERE = Path(__file__).resolve().parent


def run():
    sig = physical_rewards.interface_signature()
    archive = HERE.parent/"regression"/sig.state_sha256/"games.jsonl.gz"
    rows = []
    for line in gzip.decompress(archive.read_bytes()).splitlines():
        record = json.loads(line)
        if not any("matchSeen" in s for s in record["cause"]):
            continue
        engine = physical_rewards.make_engine()
        session = physical_rewards.make_session(engine)
        frame = session.reset(record["seed"])
        for aid in record["actions"]:
            frame = step(session, frame, aid)
        v = frame.state.vector
        names = {value+1:name for name,value in schema()["enums"]["RelicId"].items()}
        relics = [names[int(i)] for i in v[32:112:2] if i]
        rows.append(dict(seed=record["seed"],floor=int(v[3]),relics=relics,potions=list(v[17:22]),
                         deck_size=int(v[22]),actions=record["actions"]))
    write(HERE/"SURVEY.json",dict(edition=sig.metadata(),rows=rows))
    print(len(rows),Counter(rel for r in rows for rel in r["relics"]))


if __name__ == "__main__":
    run()
