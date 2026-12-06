"""Re-enter two natural boss chests with each distinct reward choice and prove the exact paid card and gold."""
from pathlib import Path
from dataclasses import replace
from .. import campaign,timed_rewards as edition,timed_inventory as prior
from ..triage import rows
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..event_results.session import deck
from . import session as rights

HERE=Path(__file__).resolve().parent


def check(seed,actions):
    e,s,f=to(prior,seed,actions)
    assert not f.policy_mask and f.page=="COMBAT_REWARD"
    assert rights.project(replace(f,supported_actions=tuple(v and j!=110 for j,v in enumerate(f.supported_actions))),e).policy_mask is None
    actual=[]
    for pick in (None,177,110,111,112):
        e,s,f=to(edition,seed,actions)
        v=f.state.vector
        assert f.policy_mask==f.supported_actions and not f.action_gaps
        q=e._inner.delegate._reward
        gold=next(a for a,(op,_) in q.choices.items() if op=="gold");amount=q.rows[q.choices[gold][1]][1]
        claim=step(s,f,gold)
        assert claim.state.vector[2]==v[2]+amount and claim.policy_mask==claim.supported_actions
        if pick is not None:
            opened=step(s,claim,110);assert opened.page=="CARD_REWARD" and opened.policy_mask==opened.supported_actions
            expected=next((row for i,row in enumerate([r for r in q.rows if r[0]==1],110) if i==pick),None)
            nextframe=step(s,opened,pick)
            assert nextframe.page=="COMBAT_REWARD" and nextframe.policy_mask==nextframe.supported_actions
            if pick==177:
                assert deck(v)==deck(nextframe.state.vector)
            else:
                assert deck(nextframe.state.vector)==deck(v)+(tuple(expected[1:3]),)
            claim=nextframe
        arrived=step(s,claim,171)
        assert arrived.page=="BOSS_CHEST_ROOM" and arrived.state.vector[6:9]==(6,0,8) and arrived.state.vector[3]==v[3]+1
        assert e._raw.raw_base[6:9]==(3,0,8)
        actual.append(dict(card_action=pick,gold_received=amount,final_money=arrived.state.vector[2],
            last_card=deck(arrived.state.vector)[-1],chest_floor=arrived.state.vector[3]))
    return dict(seed=seed,prefix=actions,branches=actual)


def run():
    seeds={1779947905639916263:377,9135495785550517300:230}
    histories={}
    from sqlite3 import connect
    import json
    with connect(campaign.RUNS/"discovery-mix-1000-v54/progress.sqlite3") as db:
        for item, in db.execute("select data from episodes"):
            row=json.loads(item)
            if row["seed"] in seeds:
                n=row["first_partial"]["step"]
                assert row["first_partial"]["after"]["gaps"]==["native_reward_legal_oracle_partial"]
                histories[row["seed"]]=row["actions"][:n]
    assert histories.keys()==seeds.keys()
    report=campaign.read(campaign.HERE/"background_native/development/random02/replays/timed-v54/COMPARISON.json")
    verified=[dict(index=x["index"],command=x["command"],offered=x["offered"]) for x in report["rows"]
        if x["floor"]==16 and x["page"] in ("CARD_REWARD","COMBAT_REWARD") and not x["before"] and not x["after"]
        and not any(x["action_review"][k] for k in ("unbound","unmatched_model_actions","missing"))]
    assert verified
    cases=[check(seed,path) for seed,path in histories.items()]
    campaign.write(HERE/"RESULT.json",dict(edition=edition.__name__,original_game=report["original_rules"]["original"],
        original_inputs=verified,original_journal=report["journal_sha256"],cases=cases))

if __name__=="__main__":run()
