"""Replay each observed lethal card and every following legal action against its physical target."""
from hashlib import sha256
from pathlib import Path
import json
import sqlite3
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from .. import campaign,episode,living_relics as candidate,targeted_hand_and_cage as parent
from ..death_family.verify import to,step
from ..ordinary_followup.powers import STRENGTH,GREMLIN
from ..oracles import living_relics as audit

HERE=Path(__file__).resolve().parent
SEEDS={737176917969872360,7927080562919908831,8925576886206055435}


def run():
    db=sqlite3.connect(campaign.RUNS/"discovery-late-10000-v39/progress.sqlite3")
    try:
        rows=[r for raw, in db.execute("select data from episodes") if (r:=json.loads(raw))["seed"] in SEEDS]
    finally:
        db.close()
    assert len(rows)==3
    cases=[]
    for row in rows:
        route=row["actions"]
        seed=row["seed"];action=route[-1];offset=993+52*(action//10-1)
        _,s,b=to(candidate,seed,route[:-1])
        card=episode.CARD[b.state.vector[1253+6*(action%10)]]
        old=to(parent,seed,route)[2]
        f=step(s,b,action)
        assert not any(old.supported_actions) and f.state.vector[offset]==GREMLIN
        assert f.state.vector[offset+1]==0 and f.state.vector[offset+STRENGTH]==b.state.vector[offset+STRENGTH]
        assert old.state.vector[offset+STRENGTH]>f.state.vector[offset+STRENGTH]
        assert not audit.audit_frame(f) and not audit.audit_transition(b,action,f)
        options=[i for i,t in enumerate(f.supported_actions) if t]
        following=[]
        for choice in options:
            _,branch,start=to(candidate,seed,route)
            after=step(branch,start,choice)
            assert not audit.audit_frame(after) and not audit.audit_transition(start,choice,after)
            following.append(dict(action=choice,page=after.page,hp=after.state.vector[0]))
        cases.append(dict(seed=seed,card=card,action=action,original_prefix=route,physical_monster=action//10-1,
            old_strength=old.state.vector[offset+STRENGTH],corrected_strength=f.state.vector[offset+STRENGTH],branches=following))
    terms={"powers.AngryPower":("onAttacked","StrengthPower"),"actions.common.ApplyPowerAction":("update","isDeadOrEscaped"),
        "cards.green.DaggerThrow":("use","DiscardAction"),"cards.green.UnderhandedStrike":("use","DamageAction"),
        "cards.colorless.SwiftStrike":("use","DamageAction")}
    methods=dump(tuple(terms));pins={}
    for name,(method,term) in terms.items():
        body=next(b for n,b in methods[name].items() if n.startswith(method+"("))
        text="\n".join(body);assert term in text
        pins[name+"."+method]=sha256(text.encode()).hexdigest()
    assert sum(len(r["branches"]) for r in cases)==16
    campaign.write(HERE/"RESULT.json",dict(retail_jar=RETAIL,original_methods=pins,cases=cases,
        edition=candidate.interface_signature().state_sha256))

if __name__=="__main__":run()
