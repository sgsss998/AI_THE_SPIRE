"""Use retired discovery seeds to test actual A20 outcomes, followed by the original return or belt choices."""
from pathlib import Path
from hashlib import sha256
import gzip
import json
import sqlite3
from .. import campaign,living_relics as previous,event_relic_balances as candidate
from ..death_family.verify import to,step
from ..event_results.session import deck,relics,REGRET,OMAMORI
from ..oracles import living_relics as audit
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from experiments.box_omamori193 import session as orig

HERE=Path(__file__).resolve().parent
KNOWN={6706847158726869639,9026790924800902058,2274490074875691846,7977541325444053689,
       3230560145365764910,1964478490015512742,6179986520354738407,2814282394037956444,3252105195018535440,
       6780522518023465323,8354033864424710404,9214626964572100756,7096570307306016646,837097395540042748,8349074033358627708}


def cases():
    result={}
    for group in ("discovery-strong-1000-v36","discovery-late-10000-v39"):
        db=sqlite3.connect(campaign.RUNS/group/"progress.sqlite3")
        try:
            for item, in db.execute("select data from episodes"):
                row=json.loads(item)
                if row["seed"] in KNOWN and row["page"]=="EVENT_RESULT_UNVERIFIED":
                    result.setdefault(row["seed"],(group,row))
        finally:
            db.close()
    assert set(result)==KNOWN
    return result


def run():
    results=[]
    for seed,(group,row) in cases().items():
        route=row["actions"]
        e,s,b=to(candidate,seed,route[:-1])
        f=step(s,b,route[-1])
        assert f.page=="EVENT_RESULT" and f.supported_actions[110],(seed,f.page,f.action_gaps)
        game=e._source._env
        w=tuple(game.observe());v=f.state.vector
        assert v[:3]==w[:3] and deck(v)==deck(w) and relics(v)==relics(w) and v[16:22]==w[16:22]
        old_e,old_s,old_b=to(previous,seed,route[:-1])
        old_f=step(old_s,old_b,route[-1]);assert old_f.page=="EVENT_RESULT_UNVERIFIED"
        if seed==8354033864424710404:
            assert deck(v)==deck(b.state.vector)+((REGRET,0),) and relics(v)[-1]==(OMAMORI,3)
            assert deck(old_f.state.vector)==deck(b.state.vector) and relics(old_f.state.vector)[-1]==(OMAMORI,2)
        if seed==2274490074875691846:
            assert b.state.vector[2770:2772]==(2,0) and v[2770:2772]==(2,1) and (v[0],v[2])==(33,190)
        if seed==6706847158726869639:
            assert v[:3]==(42,66,80) and sum(p[1]!=q[1] for p,q in zip(deck(v),deck(b.state.vector)))==2
        assert not audit.audit_frame(f) and not audit.audit_transition(b,route[-1],f)
        controls=[i for i,x in enumerate(f.supported_actions) if x]
        following=step(s,f,110)
        assert following.state.vector[6]==5 and following.state.vector[:6]==v[:6]
        results.append(dict(seed=seed,cohort=group,prefix=route,resources_before=b.state.vector[:3],
            resources_after=v[:3],old_page=old_f.page,relics=relics(v),menu=controls,menu_complete=f.policy_mask is not None))
        print(seed,f.page,controls,flush=True)
    native=campaign.read(orig.HERE/"RETAIL.json")["omamori"]
    assert native["seed"]==6000020
    classes=("events.exordium.GoopPuddle","events.exordium.BigFish","events.exordium.ShiningLight","relics.TungstenRod","relics.IncenseBurner","relics.OldCoin")
    methods=dump(classes)
    pins={c:{n:sha256("\n".join(body).encode()).hexdigest() for n,body in methods[c].items()
               if n.startswith(("buttonEffect","onEquip","onLoseHpLast","<init>"))} for c in classes}
    campaign.write(HERE/"RESULT.json", dict(candidate=candidate.interface_signature().metadata(),retail=RETAIL,methods=pins,
        original_omamori_observation_sha256=campaign.sha(orig.HERE/"RETAIL.json"),cases=results))

if __name__=="__main__":run()
