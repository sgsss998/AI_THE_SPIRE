"""Verify Tiny House's generated reward, physical upgrade, Sozu interaction and full deterministic simulator followup."""
import argparse,gzip,hashlib,json
from pathlib import Path
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(root):
    p=root/"INPUT_5192.json";d=read(p);n=read(root/"NATURAL_5192.json");tr=root/"ROUTE_5192.json.gz";r=json.loads(gzip.decompress(tr.read_bytes()))
    assert sha(tr)==n["route"] and r["actions"][:n["old_stop"]]==d["inputs"] and len(r["actions"])==n["steps"]>n["old_stop"]
    assert r["determinism"]["matched"] and r["trace_sha256"]==r["determinism"]["repeat_trace_sha256"] and r["seed"]==d["job"]["seed"]
    assert r["strategy"]==d["job"]["strategy"] and r["process_rng"]["process_initial_words"]==d["job"]["process_rng"]["initial_words"]
    count=0
    for branch in ("all","leave"):
        path=root/f"ORIGINAL_5192_{branch}.json";o=read(path);pair=read(root/f"PAIRED_5192_{branch}.json");rows=o["rows"]
        assert o["source"]=="880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b" and o["status"]=="settled"
        assert o["input"]==sha(p) and pair["input"]==sha(path) and pair["signature"]==n["signature"] and pair["matched"] and pair["first"] is None
        assert all(c["equal"] and c["original"]==c["observed"] for c in pair["checks"]);count+=len(pair["checks"])
        assert rows[0]["shelf"][int(rows[0]["cmd"].split()[1])]=="Tiny House" and rows[0]["screen"]=="BOSS_REWARD"
        assert [(r["hp"],r["max_hp"]) for r in rows[:2]]==[(17,66),(22,71)]
        assert [j for j,(a,b) in enumerate(zip(rows[0]["deck"],rows[1]["deck"])) if a!=b]==[1]
        assert rows[1]["deck"][1][0:2]==["Strike_G",1] and rows[1]["deck"][1][2]==rows[0]["deck"][1][2]
        assert [x["reward_type"] for x in rows[1]["rewards"]]==["GOLD","POTION","CARD"]
        assert rows[1]["rewards"][0]["gold"]==50 and rows[1]["rewards"][1]["potion"]["id"]=="Strength Potion"
        assert rows[-1]["screen"]=="MAP" and rows[-1]["act"]==2 and rows[-1]["hp"]==59
        assert rows[-1]["gold"]==(313 if branch=="all" else 263) and all(x[0]=="Potion Slot" for x in rows[-1]["belt"])
    return dict(signature=n["signature"],original_runs=2,paired_checks=count,act2_hp=59,act2_max_hp=71,
                natural={k:n[k] for k in ("old_stop","steps","floor","end","incomplete","gaps")})
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--evidence",type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(run(p.parse_args().evidence),indent=2))
