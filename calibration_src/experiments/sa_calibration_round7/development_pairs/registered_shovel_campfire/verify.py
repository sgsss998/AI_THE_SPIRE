"""Check the two real shovel branches and the complete seeded run against preserved input identity."""
import argparse,gzip,hashlib,json
from pathlib import Path
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(root):
    p=root/"INPUT_6638.json";d=read(p);nat=read(root/"NATURAL_6638.json");tr=root/"ROUTE_6638.json.gz";r=json.loads(gzip.decompress(tr.read_bytes()))
    assert sha(tr)==nat["route"] and r["actions"][:nat["old_stop"]]==d["inputs"] and len(r["actions"])==nat["steps"]>nat["old_stop"]
    assert r["seed"]==d["job"]["seed"] and r["strategy"]==d["job"]["strategy"] and r["process_rng"]["process_initial_words"]==d["job"]["process_rng"]["initial_words"]
    assert r["determinism"]["matched"] and r["trace_sha256"]==r["determinism"]["repeat_trace_sha256"] and nat["end"]=="loss"
    assert d["before"]["map_xy"]==[0,5]
    count=0
    for branch in ("take","skip"):
        op=root/f"ORIGINAL_6638_{branch}.json";o=read(op);paired=read(root/f"PAIRED_6638_{branch}.json")
        assert o["input"]==sha(p) and o["source"]=="880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b"
        assert o["status"]=="settled" and paired["input"]==sha(op) and paired["signature"]==nat["signature"]
        assert paired["matched"] and paired["first"] is None and all(c["original"]==c["observed"] and c["equal"] for c in paired["checks"])
        rows=o["rows"];assert rows[0]["options"]==["smith","dig","recall"] and rows[0]["cmd"]=="choose 1"
        assert rows[1]["shelf"][0][0]=="Eternal Feather" and rows[-1]["screen"]=="MAP" and rows[0]["hp"]==rows[-1]["hp"]==52
        assert rows[0]["deck"]==rows[-1]["deck"] and rows[0]["gold"]==rows[-1]["gold"]==272
        if branch=="take":assert rows[-1]["held"][-1]==rows[1]["shelf"][0]
        else:assert rows[-1]["held"]==rows[0]["held"]
        count+=len(paired["checks"])
    return dict(signature=nat["signature"],original_runs=2,paired_checks=count,map_options=rows[-1]["options"],
                natural={k:nat[k] for k in ("old_stop","steps","floor","end","incomplete")})
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--evidence",type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(verify(p.parse_args().evidence),indent=2))
