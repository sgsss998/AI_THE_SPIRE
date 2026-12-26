"""Compare complete original shuffled relic pools with the fixed engine's Silent lists, without game input."""
import argparse
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from experiments.neow_rules_patch.verify import ARCHIVE, JAR
from experiments.compact_decisions193 import DecisionEngine,make_session
from silent_env.observation import schema

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TIERS=("common","uncommon","rare","shop","boss")
SIZES=(33,30,28,17,22)
# Closed instances from the previous run. These seeds paid for cards/HP/gold/potions, not a draw from a relic pool.
SAVES=("compact_fixture_neow_maxhp_seed25","compact_fixture_neow_potions_001",
       "compact_fixture_grid193_upgrade_003","compact_fixture_grid193_remove_002",
       "compact_fixture_neow_gold_001","compact_fixture_neow_transform_seed16",
       "compact_fixture_neow_transform_seed46","compact_fixture_neow_lament_002")
PROFILE=ROOT.parent/"AI_THE_SPIRE_实机验证/20261115_SA验收/baseline/game_profile/runs"
def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def read_save(name):
    d=ROOT/"native_runtime"/name
    assert (d/"process_exit.json").is_file() and json.loads((d/"target.json").read_bytes())["saves_copied"] is False
    p=d/"game/saves/THE_SILENT.autosave"
    binary=base64.b64decode(p.read_bytes().strip(),validate=True)
    v=json.loads(bytes(byte^b'key'[i%3] for i,byte in enumerate(binary)))
    assert v["ascension_level"]==20 and v["floor_num"] in (0,1) and v["relic_seed_count"]==5
    pools=[v[t+"_relics"] for t in TIERS]
    assert tuple(map(len,pools))==SIZES and all(len(x)==len(set(x)) for x in pools)
    return v["seed"],pools,dict(instance=name,sha256=digest(p),seed=v["seed"])

def core_pools():
    enums=ROOT/"vendor/sts_lightspeed/include/constants"
    ids=dict(re.findall(r'\{RelicId::(\w+),\s*"([^"]+)"\}',(enums/"SaveFileMappings.h").read_text()))
    silent=(enums/"RelicPools.h").read_text().split("namespace Silent {",1)[1].split("namespace Defect {",1)[0]
    pools=[]
    for k in TIERS:
        row=re.search(k+r"RelicPool = \{([^}]+)",silent)
        pools.append([ids[s] for s in re.findall(r"RelicId::(\w+)",row.group(1))])
    return ids,pools

def permutations(seeds):
    vm=JAR.parent/"jre/bin/java"
    manifest=json.loads((ROOT/"native_fixture_work/BUILD.json").read_bytes())
    compiler,=[x for x in manifest["inputs"] if "ecj-" in x["path"]]
    assert digest(Path(compiler["path"]))==compiler["sha256"]
    methods=subprocess.check_output([vm,"-cp",str(ARCHIVE/"oracle_work/tools/classes")+":"+str(JAR.parent/"ModTheSpire.jar"),
        "DumpNativeBytecode",JAR,"com.megacrit.cardcrawl.dungeons.AbstractDungeon#initializeRelicList"],text=True)
    calls=methods.split("155: GETSTATIC",1)[1].split("247: INVOKESTATIC java.util.Collections.shuffle",1)[0]
    assert re.findall(r"AbstractDungeon\.(\w+)RelicPool:Ljava/util/ArrayList;",calls)==list(TIERS)
    assert calls.count(".Random.randomLong()J")==5 and calls.count("java.util.Collections.shuffle")==4
    with TemporaryDirectory() as tmp:
        subprocess.run([vm,"-jar",compiler["path"],"-1.8","-cp",str(JAR),"-d",tmp,str(HERE/"RetailRelicShuffle.java")],check=True)
        out=subprocess.check_output([vm,"-cp",tmp+":"+str(JAR),"RetailRelicShuffle",*map(str,seeds)],text=True)
    table={}
    for line in out.splitlines():
        seed,size,indices=line.split("\t");v=json.loads(indices);assert sorted(v)==list(range(int(size)))
        table.setdefault(int(seed),[]).append(v)
    assert all(tuple(map(len,v))==SIZES for v in table.values())
    return table

def histories():
    result=[]
    for p in sorted(PROFILE.glob("*THE_SILENT/[0-9]*.run")):
        r=json.loads(p.read_bytes())
        if (r["character_chosen"]!="THE_SILENT" or r["ascension_level"]!=20 or
                any(r[k] for k in ("is_trial","is_daily","is_endless")) or r.get("neow_bonus")!="RANDOM_COMMON_RELIC"
                or r.get("neow_cost")!="NONE"):
            continue
        assert r["relics"][0]=="Ring of the Snake" and len(r["relics"])>=2 and r["relics"][1] not in [
            x["key"] for x in r["relics_obtained"]]
        result.append(dict(seed=int(r["seed_played"]),obtained=r["relics"][1],source=p.name,sha256=digest(p)))
    return result

def verify():
    saves=[read_save(k) for k in SAVES]
    historic=histories()
    roll=permutations(sorted(set(range(512))|{r["seed"] for r in historic}))
    ids,engine=core_pools()
    canonical=None
    for seed,pools,_ in saves:
        recovered=[]
        for indices,pool in zip(roll[seed],pools,strict=True):
            recovered.append([x for _,x in sorted(zip(indices,pool,strict=True))])
        if canonical is None:canonical=recovered
        assert recovered==canonical
    deviations=[dict(tier=k,indices=[i for i,(x,y) in enumerate(zip(a,b,strict=True)) if x!=y])
                for k,a,b in zip(TIERS,canonical,engine,strict=True) if a!=b]
    enums=schema()["enums"]["RelicId"];names={v+1:ids[k] for k,v in enums.items() if k in ids}
    records=[]
    for seed in [*range(512),*(r["seed"] for r in historic)]:
        b=DecisionEngine();s=make_session(b);f=s.reset(seed%(1<<64))
        f=s.step(110,frame_id=f.frame_id,action_version=f.action_version)
        if f.state.vector[328:334]!=(9,8,2,0,0,1):continue
        f=s.step(111,frame_id=f.frame_id,action_version=f.action_version)
        v=b._source._current.raw_base
        expected=canonical[0][roll[seed][0][0]]
        recorded=names[int(v[34])]
        records.append(dict(seed=seed,expected=expected,observed=recorded,matched=expected==recorded,
                            counter_wire=v[35],pending_page=f.page))
    found={r["seed"]:r for r in records}
    for r in historic:
        assert found[r["seed"]]["observed"]==found[r["seed"]]["expected"]==r["obtained"]
    return dict(sizes=dict(zip(TIERS,SIZES)),closed_original_saves=[e for _,_,e in saves],
                independent_order_source="Inverted original Java shuffles on intact retail saves for each seed.",
                checked_positions=len(saves)*sum(SIZES),fixed_simulator_unshuffled_differences=deviations,
                original_seed_survey=512,offers=len([r for r in records if r["seed"]>=0]),
                mismatches=[r for r in records if not r["matched"]],offer_results=records,archived_played=historic,
                retail_jar=digest(JAR),training_eligible=False)

if __name__=="__main__":
    opt=argparse.ArgumentParser();opt.add_argument("--output",type=Path);args=opt.parse_args()
    report=verify()
    if args.output:args.output.write_text(json.dumps(report,indent=2)+"\n")
    print(report["offers"],report["checked_positions"],report["fixed_simulator_unshuffled_differences"],report["mismatches"][:6])

