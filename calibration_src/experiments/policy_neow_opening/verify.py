"""Compare native Neow button text with independent policy runs at the same game seeds."""
import argparse
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from experiments.policy_grid_integration import GridPolicySession
from silent_env.native_compare import json_hash, load_native_capture
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from .session import NeowPolicySession, talk, FIELDS

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ARCHIVE=ROOT.parent/"AI_THE_SPIRE_实机验证/20261115_SA验收"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def expected(label,gold):
    """Decode only exact labels seen in the two languages. Unknown labels raise."""
    if label in ("失去你的初始遗物， 获得一件随机boss遗物。","lose your starting relic obtain a random boss relic"):
        return (19,7,{},0,0)
    drawback=2
    cost={}
    for pattern,wire,field in (
        (r"受到 (\d+) 点伤害。 ",6,"hp_loss"),(r"失去 (\d+) 最大生命。 ",3,"max_hp_delta"),
        (r"lose (\d+) max hp ",3,"max_hp_delta"),(r"失去所有金币。 ",4,"gold_cost"),
        (r"得到一张诅咒牌。 ",5,None)):
        m=re.match(pattern,label)
        if m:
            label=label[m.end():]
            drawback=wire
            if field:
                cost[field]=gold if field=="gold_cost" else int(m[1])*(-1 if field=="max_hp_delta" else 1)
            break
    items={
        "选择并获得一张牌":(1,{"card_count":1},0,0),
        "随机获得一张稀有牌":(2,{"card_count":1},0,0),
        "从牌组中移除一张牌":(3,{"card_count":1},0,0),
        "升级一张牌":(4,{"card_count":1},0,0),
        "变化一张牌":(5,{"card_count":1},0,0),
        "choose a colorless card to obtain":(6,{"card_count":1},0,0),
        "获得 3 瓶药水":(7,{},3,0),"obtain 3 random potions":(7,{},3,0),
        "随机获得一个普通遗物":(8,{},0,0),
        "接下来 3 场战斗中的敌人将只有 1 点生命":(10,{},3,1),
        "获得 100 金币":(11,{"gold_gain":100},0,0),
        "选择并获得一张稀有无色牌":(12,{"card_count":1},0,0),
        "choose a rare colorless card to obtain":(12,{"card_count":1},0,0),
        "去除 2 张牌":(13,{"card_count":2},0,0),
        "获得一个稀有遗物":(14,{},0,0),
        "选择并获得一张稀有牌":(15,{"card_count":1},0,0),
        "变化 2 张牌":(17,{"card_count":2},0,0),
        "最大生命 +12":(18,{"max_hp_delta":12},0,0),
    }
    bonus,effects,arg2,arg3=items[label]
    return bonus,drawback,cost|effects,arg2,arg3


def openings():
    history=[]
    for path in sorted([*ARCHIVE.glob("bridge/sessions/*/raw.jsonl"),
                        *ARCHIVE.glob("next_iteration/live_v6/bridge/sessions/*/raw.jsonl")]):
        prev=None
        with path.open() as stream:
            for line in stream:
                rec=json.loads(line)
                g=rec["raw"].get("game_state") or {}
                if len(g.get("choice_list",[]))==4 and g.get("screen_type")=="EVENT" and g["screen_state"]["event_id"]=="Neow Event":
                    assert prev and prev["raw"]["game_state"]["choice_list"]==["对话"] and prev["sequence"]+1==rec["sequence"]
                    rid=rec["pending_request_id_at_receipt"]; file=path.parent/"results"/(rid+".json")
                    w=json.loads(file.read_bytes())
                    assert w["command"]=="choose 0" and w["action_id"]==110 and w["status"]=="observed_transition"
                    assert w["request_id"]==rid and w["causal_certainty"]=="temporal_only" and w["protocol_ack"] is False
                    assert all(w[k]["raw_hash"]==r["raw_hash"]==json_hash(r["raw"]) for k,r in (("before",prev),("after",rec)))
                    history.append((g,dict(path=str(path.relative_to(ARCHIVE)),seq=[prev["sequence"],rec["sequence"]],
                                           kind="temporal_only",input_sha=sha(file))))
                prev=rec
    assert len(history)==15
    pilot=ROOT/"native_runtime/compact_native_004/pilot"
    commands=[json.loads(l) for l in (pilot/"commands.jsonl").open()]
    checked=[]
    for n in range(2):
        folder=pilot/"points"/f"{n:04d}"
        s=json.loads((folder/"bridge_snapshot.json").read_bytes())
        proof=json.loads((folder/"comparison.json").read_bytes())["exact_native_capture"]
        capture=load_native_capture(folder/"native_prefix.jsonl",proof["capture_id"],
                                    bridge_log=folder/"bridge_prefix.jsonl",scope=proof["source_scope"])
        assert s==commands[n]["snapshot"] and s["raw_hash"]==json_hash(s["raw"])==capture.evidence["bridge_raw_sha256"]
        ui=capture.payload["public_ui"]
        assert ui["status"]=="captured" and ui["kind"]=="EVENT"
        assert len(ui["fields"]["dialogs"][0]["options"]) in ((1,) if n==0 else (4,))
        checked.append((s["raw"]["game_state"],proof["capture_id"]))
    assert checked[0][0]["choice_list"]==["talk"]
    history.append((checked[1][0],dict(kind="bracketed_native",capture_ids=[r[1] for r in checked])))
    return history


def run():
    env=NeowPolicySession()
    records=[]
    negatives=[]
    for game,evidence in openings():
        seed=game["seed"]
        f=env.reset(seed)
        assert f.page=="NEOW_TALK" and f.engine_steps==0 and len(f.state.vector)==3118
        legal=[n for n,b in enumerate(f.supported_actions) if b]
        assert legal==[110] and f.state.vector[1769]==1 and not any(f.state.vector[328:706])
        try:
            env.step(111,frame_id=f.frame_id,action_version=f.action_version)
        except UnverifiedSemanticsError: pass
        else: raise AssertionError("Future blessing was selectable")
        offer=env.step(110,frame_id=f.frame_id,action_version=f.action_version)
        assert offer.engine_steps==0 and offer.state.vector[2968:2970]==(2,0)
        rows=[]
        for i,(option,label) in enumerate(zip(game["screen_state"]["options"],game["choice_list"],strict=True)):
            assert option["disabled"] is False and option["choice_index"]==i and option["label"].lower()==label.lower()
            assert option["text"].strip(" []").lower()==option["label"].lower()
            b,d,values,a2,a3=expected(label.lower(),game["gold"])
            assert offer.state.vector[322+6*i:328+6*i]==(9,b,d,a2,a3,1)
            bit,*vals=offer.state.vector[2970+i*9:2979+i*9]
            assert all(bool(int(bit)&(1<<k))==(field in values) and vals[k]==values.get(field,0)
                       for k,field in enumerate(FIELDS))
            rows.append(dict(label=label,bonus=b,drawback=d,amounts=values,
                             typed_counts=[a2,a3],executable=offer.supported_actions[110+i]))
        try:
            env.step(110,frame_id=f.frame_id,action_version=f.action_version)
        except StaleFrameError: pass
        else: raise AssertionError("Talk was reusable")
        records.append(dict(seed=seed,rows=rows,evidence=evidence))
        negatives.append(env._source)
    reference=negatives[-1]
    a=talk(reference)
    for src in negatives:
        v=list(reference.state.vector)
        v[322:706]=src.state.vector[322:706]
        v[2683:2748]=[2]+[9]*64
        v[2968:3114]=[2,0]+[7]*144
        mutated=replace(reference,state=replace(reference.state,vector=tuple(v)))
        other=talk(mutated)
        assert (a.state.vector,a.supported_actions,a.action_gaps,a.policy_mask)==(other.state.vector,other.supported_actions,other.action_gaps,other.policy_mask)
    old=GridPolicySession()
    prior=old.reset(1)
    skipped=old.step(110,frame_id=prior.frame_id,action_version=prior.action_version)
    assert skipped.page=="REWARD_UNVERIFIED" and skipped.engine_steps==1
    # Normal natural execution through the new opening to GRID and on to the map.
    f=env.reset(4)
    path=[]
    for aid in (110,110,111,172,110):
        f=env.step(aid,frame_id=f.frame_id,action_version=f.action_version)
        path.append([f.page,f.engine_steps])
    assert path==[["NEOW_OFFERS",0],["GRID",1],["GRID_CONFIRM",1],["GRID_RESULT",2],["DELEGATED",2]]
    jar=ROOT/"native_runtime/compact_native_004/game/desktop-1.0.jar"
    with ZipFile(jar) as z:
        cl=sha256(z.read("com/megacrit/cardcrawl/neow/NeowReward.class")).hexdigest()
    return dict(source_sha256={p.name:sha(p) for p in (Path(__file__),HERE/"session.py",ROOT/"vendor/sts_lightspeed/include/game/Neow.h")},
                native_class_sha256=cl, observed_normal_openings=records, negative_controls=len(negatives),
                distinct_test_blessing_layouts=len({f.state.vector[322:346] for f in negatives}), legacy_seed1_after_a110=skipped.page,
                verified_seed4_grid_path=path,model_width=3118,action_width=189,training_eligible=False)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    result=run()
    if args.output:
        with args.output.open("x") as stream:
            json.dump(result,stream,ensure_ascii=False,indent=2)
            stream.write("\n")
    print(len(result["observed_normal_openings"]),result["distinct_test_blessing_layouts"],result["verified_seed4_grid_path"])
