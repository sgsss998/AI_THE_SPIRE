"""Verify the original, both orderings, identity of the bottled permanent card and repeated rollout."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(root):
    input_path=root/"INPUT_6170.json";d=read(input_path)
    assert d["burning"] and not d["before"]["stats"][13] and d["drops"]==["Bottled Tornado"]
    n=read(root/"NATURAL_6170.json");trail=root/"ROUTE_6170.json.gz";r=json.loads(gzip.decompress(trail.read_bytes()))
    assert n["route"]==sha(trail) and r["actions"][:n["old_stop"]]==d["inputs"] and len(r["actions"])==n["steps"]>n["old_stop"]
    assert r["determinism"]["matched"] and r["determinism"]["repeat_trace_sha256"]==r["trace_sha256"]
    assert r["seed"]==d["job"]["seed"] and r["strategy"]==d["job"]["strategy"]
    assert r["process_rng"]["process_initial_words"]==d["job"]["process_rng"]["initial_words"]
    total=0
    for branch in ("key_first","bottle_first"):
        orig=root/f"ORIGINAL_6170_{branch}.json";o=read(orig);paired=read(root/f"PAIRED_6170_{branch}.json")
        assert o["input"]==sha(input_path) and paired["input"]==sha(orig) and paired["signature"]==n["signature"]
        assert o["source"]=="880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b"
        assert o["status"]=="settled" and o["event"]==[dict(page="NONE",enemies=["Sentry"]*3,cmd="play 1")]
        rows=o["rows"];assert [q["reward_type"] for q in rows[0]["rewards"]]==["GOLD","RELIC","EMERALD_KEY","POTION","CARD"]
        assert rows[0]["rewards"][0]["gold"]==34
        assert rows[-1]["bottled"]==[[13,"Noxious Fumes",0]] and rows[-1]["keys"]==[False,True,False]
        assert rows[0]["bottled"]==[] and rows[0]["keys"]==[False,False,False]
        grid=next(z for z in rows if z["screen"]=="GRID")
        assert grid["offered"]==[grid["deck"][13]] and grid["offered"][0][2]
        assert paired["matched"] and paired["first"] is None
        assert all(x["equal"] and x["original"]==x["observed"] for x in paired["checks"])
        total+=len(paired["checks"])
    return dict(index=6170,signature=n["signature"],original_wins=2,comparisons=total,
                key=True,permanent_deck_index=13,bottled="Noxious Fumes",
                natural={k:n[k] for k in ("old_stop","steps","floor","end","incomplete","gaps")})

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--evidence",type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(run(p.parse_args().evidence),indent=2))
