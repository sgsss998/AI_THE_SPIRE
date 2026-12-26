"""Check both gold rows, either single row and leaving without gold on recorded fights."""
from concurrent.futures import ProcessPoolExecutor
from experiments.ordinary_reward_hooks193.audit import dump, JAR, RETAIL
from experiments.sa_calibration_round6.reference import read, sha, write
from .. import stores_and_purses as version
from ..grids.verify import step
from .pickup_receipts import HERE, sources
from .returned_gold import THIEVES, observer


def check(job):
    record,order=job
    e=version.make_engine()
    s=version.make_session(e)
    f=s.reset(record["seed"],ascension=20,final_act=True)
    actors=[]
    for index,a in enumerate(record["actions"]):
        if index==len(record["actions"])-1:
            ids=tuple(int(f.state.vector[j]) for j in range(993,1253,52))
            values=observer().values(e._source._env,f.engine_steps,ids)
            actors=[dict(slot=j,monster=x,purse=values[j],hp=int(f.state.vector[994+52*j]))
                    for j,x in enumerate(ids) if x in THIEVES]
        f=step(s,f,a)
    assert f.page=="COMBAT_REWARD"
    v=f.state.vector
    wallet=v[2]
    def gold(f):
        return {int(f.state.vector[j+2]):(int(f.state.vector[j+1]),110+(j-322)//6)
                for j in range(322,682,6) if f.state.vector[j]==4}
    start=gold(f)
    assert set(start)=={0,1}
    for kind in order:
        amount,action=gold(f)[kind]
        f=step(s,f,action)
        wallet+=amount
        assert f.state.vector[2]==wallet and kind not in gold(f)
    f=step(s,f,171)
    assert f.state.vector[6]==5 and f.state.vector[2]==wallet and f.state.vector[16:112]==v[16:112]
    return dict(seed=record["seed"],floor=int(v[3]),act=int(v[4]),old_actions=len(record["actions"]),sources=actors,
                ordinary=start[0][0],returned=start[1][0],order=order,old_gold=int(v[2]),final_gold=int(wallet))


def main():
    seeds={5278124960859666871,8392398811663009425,3000044,5000043}
    records=[r for _,r in sources() if r["seed"] in seeds]
    records.append(read(HERE.parent/"deep_state/natural/act2-54072728-floor-18.json"))
    jobs=[(r,order) for r in records for order in ((),(0,),(1,),(1,0),(0,1))]
    with ProcessPoolExecutor(3) as pool:
        checked=list(pool.map(check,jobs,chunksize=1))
    assert len(checked)==25 and sha(JAR)==RETAIL
    raw=dump(("rooms.AbstractRoom#addStolenGoldToRewards","relics.FaceOfCleric#onVictory"))
    rule=raw["rooms.AbstractRoom"]["addStolenGoldToRewards(I)V"]
    cleric=raw["relics.FaceOfCleric"]["onVictory()V"]
    assert any("STOLEN_GOLD" in l for l in rule) and any("incrementGold" in l for l in rule)
    assert any("increaseMaxHp(IZ)V" in l for l in cleric)
    write(HERE/"PURSE_RECEIPTS.json",dict(signature=version.interface_signature().state_sha256,game_jar=RETAIL,
          retail_reference=sha(HERE.parent/"death_family/thief_rewards/RESULT.json"),original_methods=raw,cases=checked))
    print("25 gold claim orders settled and returned to the map")


if __name__=="__main__":
    main()
