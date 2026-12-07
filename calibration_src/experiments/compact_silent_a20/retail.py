"""Exercise the same normal entry point and contract used by the diagnostic driver."""
from collections import Counter
import json
from pathlib import Path

from experiments.natural_policy_replay.replay import load, target
from experiments.ordinary_reward_live193.verify import verify
from silent_env.silent_a20 import MANIFEST, PolicyEngine, interface_signature, make_session

HERE = Path(__file__).resolve().parent


def opening_battles():
    result = []
    for seed in (35, 36):
        data = verify(seed, engine_factory=PolicyEngine, session_factory=make_session)
        trace = data["trace"]
        assert not any(row.get("combat_discrepancies") for row in trace)
        assert trace[-1]["native_screen"] == "MAP"
        result.append(dict(seed=seed, actions=data["actions"], native_frames=len(trace),
                           hand_occurrences=sum(row.get("matched_hand_occurrences", 0) for row in trace),
                           transports=dict(Counter(r["transport"] for r in trace if "transport" in r)),
                           gained_cards=data["added_to_deck"], originals=data["files"]))
    return result


def natural():
    _, trace = load()
    session = make_session()
    frame = session.reset(trace[0][0].game["seed"])
    for before, command, after in trace:
        choice = target(before, command)["a189"]
        if not frame.supported_actions[choice]:
            return dict(inputs=before.index, remaining=len(trace)-before.index,
                        first_stop=dict(command=command, capture=before.capture_id, gaps=frame.action_gaps),
                        terminal=False)
        frame = session.step(choice, frame_id=frame.frame_id, action_version=frame.action_version)
    assert frame.done and not any(frame.supported_actions)
    assert frame.policy_mask is not None and not any(frame.policy_mask)
    last = trace[-1][2]
    assert frame.state.vector[:2] == (last.game["current_hp"], last.game["max_hp"])
    assert frame.state.vector[3] == last.game["floor"]
    return dict(inputs=len(trace), remaining=0, terminal=True, final_hp=last.game["current_hp"],
                floor=last.game["floor"], public_screen=last.game["screen_type"], capture=last.capture_id)


if __name__ == "__main__":
    contract = interface_signature()
    contract.assert_matches(json.loads(MANIFEST.read_bytes()))
    report = dict(interface=contract.metadata(), opening_battles=opening_battles(), natural=natural(),
                  training_eligible=False)
    (HERE/"RETAIL.json").write_text(json.dumps(report, indent=2)+"\n")
    print(report["natural"])
