"""Replay all six v34 dead ends; press each restored input and validate live target identities."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from hashlib import sha256

from experiments.ordinary_reward_hooks193.audit import RETAIL,JAR,dump
from experiments.sa_calibration_round6.reference import write,sha
from .. import combat_targets_and_loot as old,followup_routes as new
from ..campaign import RUNS
from ..triage import rows
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..oracles import dome
from .descendants import ORDERS, HOUSE, MEDIUM


HERE=Path(__file__).resolve().parent
SLIMES={1779947905639916263:1,2730160568601386960:0}


def source():
    methods={
        "cards.green.AllOutAttack#use":("DamageAllEnemiesAction","DiscardAction"),
        "powers.CurlUpPower#onAttacked":("currentHealth","GainBlockAction","IF_ICMPGE"),
        "monsters.exordium.AcidSlime_L#takeTurn":("AcidSlime_M.<init>","SpawnMonsterAction","SuicideAction"),
        "monsters.exordium.SpikeSlime_L#takeTurn":("SpikeSlime_M.<init>","SpawnMonsterAction","SuicideAction"),
        "monsters.MonsterGroup#addMonster":("ArrayList.add",),
        "actions.common.DiscardAction#update":("HandCardSelectScreen.open","selectedCards",),
    }
    data=dump(tuple(methods))
    audit={}
    for name,terms in methods.items():
        cls,method=name.split("#")
        body="\n".join(next(lines for k,lines in data[cls].items() if k.split("(")[0]==method))
        assert all(t in body for t in terms),name
        audit[name]=sha256(body.encode()).hexdigest()
    assert sha(JAR)==RETAIL
    return dict(jar_sha256=RETAIL,methods=audit)


def branch(row):
    _,_,prior=to(old,row["seed"],row["actions"])
    assert not legal(prior)
    e,s,f=to(new,row["seed"],row["actions"])
    actions=legal(f);assert actions and not dome.audit_frame(f)
    side=SLIMES.get(row["seed"])
    slots=[]
    if side is not None:
        ids=[z[0] for z in HOUSE.ROWS(f.state.vector)]
        for index,raw in enumerate(ORDERS[side]):
            if raw!=-1:
                slots.append(index)
            else:
                assert ids[index] in (*HOUSE.CHILDREN,HOUSE.PARENT) and f.state.vector[994+52*index]==0
        assert any(mid==MEDIUM[side] for mid in ids)
    outcomes=[]
    for i,action in enumerate(actions):
        if i:e,s,f=to(new,row["seed"],row["actions"])
        if side is not None and (10<=action<60 or 75<=action<100):
            target=action//10-1 if action<60 else (action-75)//5
            assert target in slots and f.state.vector[999+52*target]
        after=step(s,f,action)
        assert after.frame_id!=f.frame_id and not dome.audit_frame(after) and not dome.audit_transition(f,action,after)
        outcomes.append(dict(action=action,page=after.page,floor=int(after.state.vector[3]),hp=int(after.state.vector[0]),
            actor_hp=[int(z[1]) for z in HOUSE.ROWS(after.state.vector) if z[0]],controls=legal(after)))
    return dict(seed=row["seed"],floor=row["engine_floor"],prefix=row["actions"],previous_page=prior.page,
                active_positions=slots,actual_branches=outcomes)


def main():
    witnesses=[r for _,r in rows(RUNS/"discovery-300-v34") if r["reason"]=="unsupported" and r["page"]=="DELEGATED"]
    assert len(witnesses)==6
    origins=source()
    with ProcessPoolExecutor(2) as pool:
        checked=list(pool.map(branch,witnesses))
    write(HERE/"FOLLOWUP.json",dict(original=origins,cases=checked,interface=new.interface_signature().metadata()))
    print("Replayed",len(checked),"old stops and",sum(len(c["actual_branches"]) for c in checked),"physical branches")


if __name__=="__main__":
    main()
