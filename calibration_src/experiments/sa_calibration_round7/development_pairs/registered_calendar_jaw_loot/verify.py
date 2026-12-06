"""Verify the pending physical Regret, actual final hands, controlled victories, and natural route."""
import argparse,gzip,hashlib,json
from pathlib import Path
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(folder):
    ip=folder/"INPUT_3245.json";data=read(ip);h=folder/"HAND_AND_QUEUE.json";hand=read(h)
    assert sha(ip)==hand["input"] and hand["pre"]["q"]==[] and hand["pre"]["hand"]==hand["post"]["hand"]==[["Regret",16,False],["Pain",13,False]]
    assert hand["post"]["q"]==[["Regret",16,False,False,2]] and hand["pre"]["raw_player"][0]==8
    n=read(folder/"NATURAL_3245.json");route=folder/"ROUTE_3245.json.gz";r=json.loads(gzip.decompress(route.read_bytes()))
    assert sha(route)==n["route"] and r["determinism"]["matched"] and r["trace_sha256"]==r["determinism"]["repeat_trace_sha256"]
    assert r["seed"]==data["job"]["seed"] and r["strategy"]==data["job"]["strategy"] and r["process_rng"]["process_initial_words"]==data["job"]["process_rng"]["initial_words"]
    assert r["actions"][:n["old_stop"]]==data["inputs"] and n["end"]=="loss" and len(r["actions"])==n["steps"]>n["old_stop"]
    checks=0
    for branch in ("registered_hand","control_without_regret","calendar_only"):
        p=folder/f"ORIGINAL_3245_{branch}.json";o=read(p);pair=read(folder/f"PAIRED_3245_{branch}.json")
        assert o["status"]=="settled" and o["source"]=="880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b"
        assert o["input"]==sha(ip) and pair["original_sha256"]==sha(p) and n["signature"]==pair["signature"]
        assert o["event"][-1]["cmd"]=="end" and o["rows"][0]["hp"]==o["rows"][-1]["hp"]==5
        if branch!="calendar_only":
            assert o["hand_receipt"]==sha(h) and o["event"][-1]["hand"]==(["Regret","Pain"] if branch=="registered_hand" else ["Pain"])
        assert o["rows"][0]["rewards"][0]["gold"]==12 and o["rows"][0]["rewards"][1]["potion"]["id"]=="SmokeBomb"
        assert pair["matched"] and pair["first"] is None and all(c["matched"] and c["original"]==c["candidate"] for c in pair["checks"])
        checks+=len(pair["checks"])
    return dict(signature=n["signature"],original_wins=3,comparisons=checks,initial_hp=5,end_hp=5,
                queued_card="Regret",hand=["Regret","Pain"],natural={k:n[k] for k in ("old_stop","steps","floor","end","incomplete")})
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--evidence",type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(run(ap.parse_args().evidence),indent=2))
