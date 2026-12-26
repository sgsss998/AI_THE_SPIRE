from hashlib import sha256
from pathlib import Path
from ....deep_state.natural import run
from ....death_family.verify import deep, to
from experiments.ordinary_reward_hooks193.audit import RETAIL, JAR, dump
from experiments.sa_calibration_round6.reference import read,write,sha
from . import candidate
HERE=Path(__file__).resolve().parent


def sources():
    rules={"powers.PoisonPower#atStartOfTurn":("PoisonLoseHpAction.<init>","addToBot"),
           "actions.unique.PoisonLoseHpAction#update":("DamageInfo$DamageType.HP_LOSS","AbstractCreature.damage"),
           "monsters.exordium.SlimeBoss#damage":("currentHealth","maxHealth","setMove","createIntent"),
           "monsters.exordium.SlimeBoss#takeTurn":("currentHealth","SpikeSlime_L.<init>","AcidSlime_L.<init>")}
    result={}
    for term,need in rules.items():
        cl,fn=term.split("#");table=dump((term,))[cl]; key,code=next(iter(table.items()));text="\n".join(code)
        assert all(k in text for k in need),(term,need)
        result[cl+"."+key]=sha256(text.encode()).hexdigest()
    assert sha(JAR)==RETAIL
    return dict(original=RETAIL,methods=result)

def replay_one(suffix):
    path=run.HERE/("run-54073952-"+suffix+".json")
    prior=read(path)
    seed=prior["seed"];acts=prior["actions"]
    old=to(run.runtime,seed,acts)[2];e,owner,now=to(candidate,seed,acts)
    assert not deep.allowed(old) and deep.allowed(now)
    assert now.state.vector[1045]==candidate.base.attach_slime_boss.__globals__["PARENT"] and now.state.vector[1046]==0
    native_ids=sorted(b.policy_id for b in e._source._current.bindings)
    assert native_ids==deep.allowed(now) and not any(20<=a<30 for a in native_ids)
    continuation=run.follow(seed,prior["budget"],prior["branch_from_floor"],flavor=prior["variant"],edition=candidate,from_record=path)
    assert run.replay(continuation)
    return dict(initial_archive_sha256=sha(path),prior_actions=len(acts),unblocked=native_ids,after_split=run.snapshot(now),continued=continuation)

if __name__=="__main__":
    for suffix in ("0--40-10","12--32-2"):
        result=replay_one(suffix);write(HERE/("ROUTE-"+suffix+".json"),result)
        print(suffix,result["continued"]["reason"],result["continued"]["end"],flush=True)
    write(HERE/"RETAIL.json",sources())
