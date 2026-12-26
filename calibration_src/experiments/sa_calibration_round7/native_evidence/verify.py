"""Negative controls for original entity, card UUID, menu, corpse identity, and elapsed-input distinctions."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from .. import campaign
from ..background_native import adjudicate as base
from . import compare,sleep,source

HERE=Path(__file__).resolve().parent


def run():
    root=campaign.HERE/"background_native/development"
    results=[]
    for n,(count,groups,acks,corpses,curse) in enumerate(((187,3650,2,0,0),(395,7061,4,6,0),(105,1905,1,0,4)),1):
        folder=root/f"random0{n}"
        r=campaign.read(folder/"replays/timed-v54/COMPARISON.json")
        assert r["passing_in_measured_scope"] and r["naturally_replayed"] and not r["unbound_or_different"]
        assert (r["original_inputs"],r["field_group_checks"],len(r["acknowledged_only"]),len(r["reviewed_corpse_display"]),
                len(r["automatic_end_of_turn"]))==(count,groups,acks,corpses,curse)
        results.append(dict(seed=r["seed"],inputs=count,fields=groups,acknowledgements=acks,corpse_display=corpses,curse_callbacks=curse,
            sha256=campaign.sha(folder/"replays/timed-v54/COMPARISON.json")))
    folder=root/"random03/recording";rows=base.rows(folder/"ACTIONS.jsonl")
    j=base.rows(folder/next(iter(base.read(folder/"RESULT.json")["native_logs"])))
    calls={row["seq"]:row["data"] for row in j if row["kind"]=="native_card_invoked"}
    caps={q["data"]["capture_id"]:q["data"]["pre"] for q in j if q["kind"]=="native_capture"}
    d=next(x for x in r["raw_findings"] if x["kind"]=="additional_native_cast_needs_binding");i=d["index"]-1
    assert source.doubt(d,rows[i],r["rows"][i],calls)
    bad=deepcopy(calls);bad[d["callbacks"][0]]["card"]["uuid"]="unrelated"
    assert not source.doubt(d,rows[i],r["rows"][i],bad)
    bad=deepcopy(calls);bad[d["callbacks"][0]]["source"]="unverified"
    assert not source.doubt(d,rows[i],r["rows"][i],bad)
    stale=deepcopy(rows[i]);stale["before"]["raw"]["capture_alignment"]["native_record_sequence"]=d["callbacks"][0]
    assert not source.doubt(d,stale,r["rows"][i],calls)
    issue=next(x for x in r["raw_findings"] if x["kind"]=="state" and x["phase"]=="after")
    rec=rows[issue["index"]-1];snap=rec["after"];cid=snap["raw"]["capture_alignment"]["capture_id"]
    assert source.sleeping(issue,rec,caps[cid])
    bad=deepcopy(issue);bad["fields"]["all_living_monster_powers"]["model"][0]["metallicize"]=7
    assert not source.sleeping(bad,rec,caps[cid])
    assert len(r["sleep_flag_comparisons"])==44 and {v["expected"] for v in r["sleep_flag_comparisons"]}=={0,1}
    assert all(v["matched"] for v in r["sleep_flag_comparisons"])
    second=root/"random02";raw=campaign.read(second/"replays/timed-v54/COMPARISON.json");seq=base.rows(second/"recording/ACTIONS.jsonl")
    corpse=raw["reviewed_corpse_display"][0];assert compare.corpse_safe(corpse,raw,seq)
    bad=deepcopy(corpse);bad["actors"][0]["id"]="Darkling";assert not compare.corpse_safe(bad,raw,seq)
    bad=deepcopy(corpse);bad["actors"][0]["hp"]=1;assert not compare.corpse_safe(bad,raw,seq)
    bad=deepcopy(raw);idx=corpse["index"]-1+int(corpse["phase"]=="after")
    bad["rows"][idx]["action_review"]["missing"]=[110];assert not compare.corpse_safe(corpse,bad,seq)
    altered=deepcopy(r);altered["rows"][0]["before"]={"page":{"original":1,"model":5}}
    assert compare.pages(altered,rows,r["acknowledged_only"])
    campaign.write(HERE/"RESULT.json",dict(samples=results,inputs=sum(x["inputs"] for x in results),field_groups=sum(x["fields"] for x in results),
        tests_rejected=["wrong_card_uuid","wrong_callback_source","call_before_input","wrong_metallicize","reviving_enemy",
            "living_enemy","missing_action_after_death","unrelated_page"],original_rules=source.rules(),sleep_phase_samples=44))

if __name__=="__main__":run()
