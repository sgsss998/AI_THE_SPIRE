"""Replay the six original development stops without filling unknown event buttons."""
import gzip
import json
from .. import campaign,hand_potions_and_rewards as current,queued_hand_effects as previous
from ..oracles import hand_potions
from ..event_results import session as game

def replay(module,row):
    engine=module.make_engine()
    session=module.make_session(engine);frame=session.reset(row["seed"],ascension=20,final_act=True)
    for action in row["actions"]:
        assert frame.supported_actions[action]
        frame=session.step(action,frame_id=frame.frame_id,action_version=frame.action_version)
    assert frame.page=="EVENT_RESULT_UNVERIFIED" and not frame.done and frame.policy_mask is None and not any(frame.supported_actions)
    return engine,frame


def run():
    rows=[]
    source=campaign.RUNS/"discovery-strong-1000-v36"
    for path in sorted(source.glob("shard-*.jsonl.gz")):
        with gzip.open(path,"rt") as stream:
            rows.extend(r for line in stream if (r:=json.loads(line))["page"]=="EVENT_RESULT_UNVERIFIED")
    checks=[]
    for row in rows:
        _,old=replay(previous,row);engine,now=replay(current,row)
        v=now.state.vector;physical=engine._source._env.observe()
        assert not any(old.state.vector[:6]) and v[:6]==tuple(physical[:6]) and v[3]>0
        assert game.deck(v)==game.deck(physical) and game.relics(v)==game.relics(physical)
        assert v[16:22]==tuple(physical[16:22]) and not hand_potions.audit_frame(now)
        checks.append(dict(seed=row["seed"],steps=len(row["actions"]),old_resources=list(old.state.vector[:6]),
            resources=list(v[:6]),verified_cards=len(game.deck(v)),verified_relics=len(game.relics(v)),
            buttons_verified=False,source_cohort=source.name))
    assert len(checks)==6
    campaign.write(campaign.HERE/"event_results/HOLDINGS.json",dict(results=checks,source_manifest=campaign.sha(source/"manifest.json"),
        module=current.interface_signature().state_sha256))

if __name__=="__main__":run()
