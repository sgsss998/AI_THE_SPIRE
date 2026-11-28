"""Replay every archived stop and exercise each of the restored alternatives independently."""
import gzip
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256

from experiments.ordinary_reward_hooks193.audit import JAR, RETAIL, dump
from ... import episode
from ...death_family.verify import deep, step, to
from ...oracles import physical as extended
from .. import survey as disk
from . import candidate, survey

GROUPS={
    22:"curl",1000019:"curl",3000044:"curl",5000027:"curl",17000043:"curl",
    5000011:"spore_potion",5000052:"queued_discard",8000040:"corpse_explosion",17000044:"unpoisoned_specimen",
}
def retail_rules():
    names={
        "powers.CorpseExplosionPower#onDeath":("areMonstersBasicallyDead","currentHealth:I","maxHealth:I","amount:I","IMUL","DamageAllEnemiesAction.<init>"),
        "relics.TheSpecimen#onMonsterDeath":("LDC Poison","hasPower","IFEQ","ApplyPowerToRandomEnemyAction"),
        "powers.CurlUpPower#onAttacked":("currentHealth:I","IF_ICMPGE","GainBlockAction"),
        "monsters.AbstractMonster#damage":("AbstractMonster.die()V","AbstractMonster.loseBlock()V"),
        "powers.SporeCloudPower#onDeath":("VulnerablePower.<init>","addToTop"),
        "cards.green.Survivor#use":("GainBlockAction","DiscardAction"),
        "actions.common.DiscardAction#update":("HandCardSelectScreen.open","wereCardsRetrieved","moveToDiscardPile"),
    }
    methods=dump(tuple(names));proof={}
    for term,terms in names.items():
        cls,fn=term.split("#"); des,lines=next((k,v) for k,v in methods[cls].items() if k.split("(")[0]==fn)
        code="\n".join(lines);assert all(x in code for x in terms),(term,[x for x in terms if x not in code])
        proof[cls+"."+des]=dict(sha256=sha256(code.encode()).hexdigest(),checks=terms)
    assert disk.sha(JAR)==RETAIL
    return dict(retail_jar=RETAIL,methods=proof)

def job(row):
    seed=row["seed"];acts=row["actions"];src,owner,f=to(candidate,seed,acts)
    ids=deep.allowed(f); result=dict(seed=seed,floor=int(f.state.vector[3]),prefix=acts,old_gaps=row["cause"],actions=ids,gaps=f.action_gaps)
    if seed not in GROUPS:
        assert not ids
        return result
    kind=GROUPS[seed];w=survey.old.r3.ordinary.observer().inspect(src._source._env)
    dead=[n for n,m in enumerate(w["rows"]) if not m["targetable"]]
    assert ids==sorted(b.policy_id for b in src._source._current.bindings)
    assert not any(a//10-1 in dead for a in ids if 10<=a<60)
    if kind=="curl":assert all(f.state.vector[996+52*j]==0 for j in dead)
    if kind=="corpse_explosion":assert [m['hp'] for m in w['rows']]==[0,3]
    if kind=="unpoisoned_specimen":assert w["has_specimen"] and all(w["rows"][j]["powers"].get("POISON",0)==0 for j in dead)
    result.update(kind=kind,first=episode.snapshot(f,True),physical=w,branches=[])
    for pos,aid in enumerate(ids):
        if pos:src,owner,f=to(candidate,seed,acts)
        g=step(owner,f,aid)
        assert not extended.audit_frame(g) and not extended.audit_transition(f,aid,g)
        b=dict(action=aid,after=episode.snapshot(g,True))
        if kind=="spore_potion":
            before=[int(f.state.vector[i]) for i in range(1253,1313,6) if f.state.vector[i]]
            after=[int(g.state.vector[i]) for i in range(1253,1313,6) if g.state.vector[i]]
            expected=before+([int(f.state.vector[323+6*(aid-110)])] if aid!=177 else [])
            assert Counter(after)==Counter(expected)
        if f.state.vector[26:28]==(22,1) and src._source._current.hand_order.selected and g.supported_actions[172]:
            z=step(owner,g,172);b["confirmed"]=episode.snapshot(z,True)
            assert not extended.audit_frame(z) and not extended.audit_transition(g,172,z)
        result["branches"].append(b)
    end=episode.trial(seed,'fixed',cap=1200,runtime=candidate,verify_repeat=False)
    result["same_strategy_end"]={k:end[k] for k in ("reason","page","engine_floor","cause")}
    result["same_strategy_end"]["steps"]=len(end["actions"])
    return result

def run():
    ref=next(path for path in (survey.HERE.parents[1]/"regression").glob("*/RESULT.json") if disk.read(path)["edition"].endswith(".first_act_bosses"))
    report=disk.read(ref);archive=ref.with_name("games.jsonl.gz")
    assert disk.sha(archive)==report["archive_sha256"]
    old=[r for line in gzip.open(archive) if "death_boundary_unknown" in (r:=json.loads(line))["cause"]]
    assert [(r['seed'],r['actions']) for r in old]==[(r['seed'],r['actions']) for r in survey.rows()]
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(job,old))
    return dict(parent=report["interface"]["state_sha256"],archive=report["archive_sha256"],retail_rules=retail_rules(),cases=rows)

if __name__=="__main__":
    a=run();disk.write(survey.HERE/"RESULT.json",a)
    print([(r['seed'],len(r['actions']),r.get('same_strategy_end')) for r in a['cases']])
