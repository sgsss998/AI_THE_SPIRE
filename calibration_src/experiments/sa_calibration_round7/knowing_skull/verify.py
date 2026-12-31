"""Compare every native price and exercise each original option from the same public position."""
from hashlib import sha256
from numbers import Integral
from .. import campaign,skull_decisions
from ..wall.verify import step,legal
from . import session
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

def enter(report):
    engine=skull_decisions.make_engine();s=skull_decisions.make_session(engine)
    f=s.reset(report["seed"],ascension=20,final_act=True)
    for row in report["rows"]:
        if row["index"]==392:return s,f
        if row["status"]=="executed":f=step(s,f,row["public_action"])
        for _,a in row.get("incidental_actions",[]):f=step(s,f,a)
    raise AssertionError("No skull room")


def vector_prices(frame):
    v=frame.state.vector
    return [int(v[2971+9*j]) for j in range(4)]


def run():
    folder=campaign.HERE/"background_native/development/random02"
    report=campaign.read(folder/"replays/v45/COMPARISON.json")
    old=campaign.read(folder/"replays/v44-stage-transition/COMPARISON.json")
    raw=[__import__("json").loads(x) for x in (folder/"recording/ACTIONS.jsonl").open()]
    assert (old["checked_original_inputs"],report["checked_original_inputs"])==(394,395)
    assert old["rows"][391]["after"]["resources"]["model"][0]==9
    assert all(not row["before"] and not row["after"] for row in report["rows"][391:])
    branches=[]
    for a in (105,110,111,112,113):
        s,f=enter(report);assert legal(f)==[105,110] and f.state.vector[:3]==(15,71,9)
        try:step(s,f,111)
        except UnverifiedSemanticsError:pass
        else:raise AssertionError("Gold is not on the introduction")
        intro=f
        if a==105:
            f=step(s,f,105)
            assert f.page=="KNOWING_SKULL_INTRO" and legal(f)==[110] and not any(f.state.vector[17:22])
        f=step(s,f,110)
        assert f.engine_steps==intro.engine_steps+(a==105) and f.state.vector[:3]==intro.state.vector[:3]
        assert vector_prices(f)==[6]*4 and f.state.vector[2970+9+3]==90
        try:s.step(110,frame_id=intro.frame_id,action_version=intro.action_version)
        except StaleFrameError:pass
        else:raise AssertionError("Introduction can be spent twice")
        if a==105:
            branches.append(dict(action=a,resources=list(f.state.vector[:3]),menu=legal(f)))
            continue
        after=step(s,f,a);v=after.state.vector
        assert v[0]==9 and v[2]==(99 if a==111 else 9)
        if a==113:
            assert after.page=="KNOWING_SKULL_LEAVE" and legal(after)==[105,110]
            after=step(s,after,110)
            assert after.state.vector[6]==5 and after.state.vector[:3]==v[:3]
        else:
            assert vector_prices(after)==[6+int(i==a-110) for i in range(4)]
        if a==112:assert v[22]==f.state.vector[22]+1
        if a==110:assert v[17]!=0 and v[18]!=0
        branches.append(dict(action=a,resources=list(v[:3]),following_page=after.page,deck_size=int(v[22]),
                             following_prices=vector_prices(after) if a!=113 else None))
    methods=dump(("events.city.KnowingSkull",))["events.city.KnowingSkull"]
    prices=[r["before"]["raw"]["game_state"]["screen_state"]["options"] for r in raw[392:395]]
    assert [p[0]["text"].split("Lose ")[1].split(" HP")[0] for p in prices]==["6","7","8"]
    assert [raw[i]["after"]["raw"]["game_state"]["current_hp"] for i in (391,392,393,394)]==[15,9,2,0]
    campaign.write(session.HERE/"RESULT.json",dict(seed=report["seed"],edition=report["signature"]["state_sha256"],
        original_game=RETAIL,method_hashes={n:sha256("\n".join(b).encode()).hexdigest() for n,b in methods.items()},
        journal_sha256=report["journal_sha256"],original_positions=[392,393,394,395],original_hp=[15,9,2,0],
        comparisons_before=394,comparisons_after=395,observed_original_prices=prices,branches=branches))

if __name__=="__main__":run()
