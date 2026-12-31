"""Replay every previously blocked v30 battle and every sampled post-removal leave."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import read,write,sha
from .. import combat_targets_and_loot as new, city_claims as old
from ..campaign import RUNS
from ..triage import rows
from ..death_family.verify import step,to
from ..oracles import stasis as audit
from ..wall.verify import legal
from ..combat_edges.campaign_stops.verify_turn import sources

HERE = Path(__file__).resolve().parent


def sample(row):
    _,_,blocked=to(old,row["seed"],row["actions"])
    assert not legal(blocked) and blocked.action_gaps==("death_boundary_unknown",)
    _,_,restored=to(new,row["seed"],row["actions"])
    assert legal(restored) and restored.supported_actions==restored.policy_mask and not audit.audit_frame(restored)
    branches=[]
    for action in legal(restored):
        _,session,frame=to(new,row["seed"],row["actions"])
        after=step(session,frame,action)
        assert after.frame_id!=frame.frame_id and not audit.audit_frame(after) and not audit.audit_transition(frame,action,after)
        branches.append(dict(action=action,next_page=after.page,hp=after.state.vector[0],floor=after.state.vector[3]))
    return dict(seed=row["seed"],old_page=blocked.page,prefix=row["actions"],floor=row["engine_floor"],branches=branches)


def main():
    offenders = [r for _,r in rows(RUNS/"discovery-300-v30") if r["cause"]==["death_boundary_unknown"]]
    assert len(offenders)==6
    with ProcessPoolExecutor(2) as pool:
        cases=list(pool.map(sample,offenders))
    cohort={r["seed"]:r for _,r in rows(RUNS/"discovery-300-v29")}
    leaves=[]
    for game in read(HERE.parent/"reward_options/V29.json"):
        for point in game["rows"]:
            if point["page"]!="REMOVE_LEAVE":
                continue
            actions=cohort[game["seed"]]["actions"][:point["i"]]
            engine,s,f=to(new,game["seed"],actions)
            r=engine._removal
            assert f.page=="REMOVE_LEAVE" and f.policy_mask==f.supported_actions and legal(f)==[110]
            before=r.final_map;kind=r.kind
            after=step(s,f,110)
            v=after.state.vector
            assert v[6]==5 and v[:6]==before.state.vector[:6] and v[16:112]==before.state.vector[16:112]
            assert v[706:898]==before.state.vector[706:898] and after.engine_steps==f.engine_steps
            leaves.append(dict(seed=game["seed"],kind=kind,actions=actions,remaining_cards=int(v[22]),hp=int(v[0])))
    assert len(leaves)==14
    write(HERE/"TARGETS.json",dict(battles=cases,opening_leave=leaves,original=sources(),signature=new.interface_signature().metadata()))
    print("Physical combat branches",sum(len(c["branches"]) for c in cases),"and",len(leaves),"two-card removals")


if __name__=="__main__":
    main()
