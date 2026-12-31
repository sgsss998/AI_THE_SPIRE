"""Recheck each real object, War Paint's permanent targets, the potion alternatives and repeated original input routes."""
import argparse,gzip,hashlib,json
from pathlib import Path
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(root):
    count=0;signatures=set();cases=[]
    for i in (6102,6546):
        src=root/f"INPUT_{i}.json";d=read(src);n=read(root/f"NATURAL_{i}.json");signatures.add(n["signature"])
        tr=root/f"ROUTE_{i}.json.gz";r=json.loads(gzip.decompress(tr.read_bytes()))
        assert sha(tr)==n["route"] and r["determinism"]["matched"] and r["trace_sha256"]==r["determinism"]["repeat_trace_sha256"]
        assert r["actions"][:n["old_stop"]]==d["inputs"] and len(r["actions"])==n["steps"]>n["old_stop"]
        assert d["job"]["seed"]==r["seed"] and d["job"]["strategy"]==r["strategy"] and r["process_rng"]["process_initial_words"]==d["job"]["process_rng"]["initial_words"]
        for branch in ("all","skip"):
            orig=root/f"ORIGINAL_{i}_{branch}.json";o=read(orig);paired=read(root/f"PAIRED_{i}_{branch}.json");rows=o["rows"]
            assert o["source"]=="880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b" and o["status"]=="settled"
            assert o["input"]==sha(src) and paired["input"]==sha(orig) and paired["signature"]==n["signature"]
            assert paired["matched"] and paired["first"] is None and all(a["equal"] and a["original"]==a["observed"] for a in paired["checks"])
            assert rows[0]["screen"]=="BOSS_REWARD" and rows[0]["shelf"][int(rows[0]["cmd"].split()[1])][0]=="Calling Bell"
            grid=next(z for z in rows if z["screen"]=="GRID");assert grid["grid"][0][0]=="CurseOfTheBell" and grid["confirm"]
            assert rows[-1]["screen"]=="MAP" and rows[-1]["act"]==2 and rows[-1]["deck"][-1][0]=="CurseOfTheBell"
            assert [v[2] for v in rows[0]["deck"]]==[v[2] for v in rows[-1]["deck"][:-1]]
            initial=next(z["shelf"] for z in rows if z["screen"]=="COMBAT_REWARD");new=rows[-1]["owned"][len(rows[0]["owned"])+1:]
            first_belt=rows[0]["belt"][0][0]
            assert first_belt==("ColorlessPotion" if i==6102 else "FearPotion")
            if branch=="skip":
                assert new==[] and rows[-1]["belt"][0][0]=="Potion Slot" and any(z.get("label")=="discard potion" for z in rows)
                assert any(z.get("label")=="dismiss warning" for z in rows)
            else:
                assert [(v[0],v[2]) for v in new]==[(initial[j][0],initial[j][2]) for j in o["order"]]
                assert rows[-1]["belt"][0][0]==first_belt
                ranks=[j for j,(x,y) in enumerate(zip(rows[0]["deck"],rows[-1]["deck"])) if x[1]!=y[1]]
                assert ranks==([7,10] if i==6546 else [])
            count+=len(paired["checks"])
        cases.append({k:n[k] for k in ("index","old_stop","steps","floor","end","incomplete","gaps")})
    assert len(signatures)==1
    return dict(signature=signatures.pop(),controlled_original_runs=4,paired_checks=count,old_stops_crossed=2,
                war_paint_deck_indices_zero_based=[7,10],simulator_reserves_relics_before_virtual_curse_confirm=True,cases=cases)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--evidence",type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(run(p.parse_args().evidence),indent=2))
