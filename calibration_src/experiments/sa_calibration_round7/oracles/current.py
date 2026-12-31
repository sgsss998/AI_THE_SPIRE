"""Run the fixed original witnesses against the candidate's declared action and observation contract."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
from . import verify as old
from ..seven_runner import geometry


def rewards(module):
    journal=old.original_inputs()
    seed=journal[0]["before"]["raw"]["game_state"]["seed"]%(1<<64)
    path=old.checked_file(old.R5,"replay/RESULT.json")
    records=old.read(path)["records"]
    _,_,_,frozen=old.checkpoint(old.r5,seed,records)
    e=module.make_engine()
    s=module.make_session(e)
    f=s.reset(seed)
    for row in records[:128]:
        for aid in row["actions_executed"]:
            f=old.step(s,f,aid)
    sig=module.interface_signature()
    sig.assert_model_dimensions(len(f.state.vector),len(f.supported_actions))
    bugs=old.compare("missing_reward_actions",journal[128]["legal"],old.view.allowed(frozen))
    assert bugs and not old.view.allowed(frozen)
    issues=[];mutations={};steps=[]
    for row in journal[128:133]:
        aid=row["aid"];idx=row["index"]
        issues.extend(old.compare("reward_actions",row["legal"],old.view.allowed(f)))
        observed=old.view.model(f,e)
        for key,expected in old.view.original(row["before"]).items():
            issues.extend(old.compare("reward_before_"+key,expected,observed.get(key)))
        if aid not in old.view.allowed(f):break
        g=old.step(s,f,aid);observed=old.view.model(g,e)
        for key,expected in old.view.original(row["after"]).items():
            issues.extend(old.compare("reward_after_"+key,expected,observed.get(key)))
        checks=module.checks
        issues.extend(checks.audit_frame(f)+checks.audit_transition(f,aid,g)+checks.audit_frame(g))
        deck_tail=706+2*(len(observed["deck"])-1)
        mutation={129:{2:f.state.vector[2]},130:{17:f.state.vector[17]},132:{deck_tail:0,deck_tail+1:0}}.get(idx)
        if mutation:
            caught=checks.audit_transition(f,aid,old.altered(g,mutation))
            assert caught,"Altered reward did not fail independent check"
            mutations[str(idx)]=[c["kind"] for c in caught]
        steps.append(dict(index=idx,action=aid,expected_actions=row["legal"],gold=observed["resources"][2],
            belt=observed["potions"],deck_size=len(observed["deck"]),original_before=row["before"]["raw_hash"],
            original_after=row["after"]["raw_hash"]))
        f=g
    return dict(seed=str(seed),original_reward_rows=old.view.original(journal[128]["before"])["rewards"],
        historical_detections=bugs,candidate_steps=steps,candidate_issues=issues,injected_tests=mutations)


def run(name,output):
    edition=import_module(name)
    sig=edition.interface_signature()
    with geometry.using(sig):
        data=dict(candidate=name,geometry=[sig.observation_dimension,sig.actions],
            references="fixed development witnesses",tea=old.tea(edition),rewards=rewards(edition),living_wall=old.wall(edition))
    data["historical_bugs_caught"]=sum(bool(data[k]["historical_detections"]) for k in ("tea","rewards","living_wall"))
    data["candidate_issues"]=sum(len(data[k]["candidate_issues"]) for k in ("tea","rewards","living_wall"))
    old.write(output,data)
    if data["candidate_issues"] or data["historical_bugs_caught"]!=3:raise ValueError("Historical witnesses differ")
    print(data["geometry"],data["historical_bugs_caught"],data["candidate_issues"],flush=True)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__);cli.add_argument("edition");cli.add_argument("output",type=Path)
    args=cli.parse_args();run(args.edition,args.output)
