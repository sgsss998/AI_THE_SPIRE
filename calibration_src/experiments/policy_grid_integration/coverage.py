"""Find the first coverage and navigation gaps in ordinary deterministic A20 simulations."""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
from random import Random
from . import GridPolicySession
from experiments.reward_ui_adapter.adapter import read_rows, Unsupported
from silent_env.observation import schema

HERE = Path(__file__).resolve().parent
SCHEMA = schema()
SCREEN = {v:k for k,v in SCHEMA["enums"]["ScreenState"].items()}
SCREEN[10] = "NATIVE_CARD_REWARD_OVERLAY"
EVENT = {v+1:k for k,v in SCHEMA["enums"]["Event"].items()}


def describe(frame):
    v = frame.state.vector
    published = bool(v[4])
    return dict(page=frame.page, screen=SCREEN[int(v[6])], floor=int(v[3]) if published else None,
                event=EVENT.get(int(v[9])) if not v[7] and int(v[6]) == 1 else None,
                in_battle=bool(v[7]), gaps=list(frame.action_gaps))


def choose(actions, rng):
    """Sample a playable card if available. Otherwise consider all supported non-discard choices."""
    plays = [a for a in actions if a < 60]
    alternatives = [a for a in actions if a not in range(105,110)]
    return rng.choice(plays or alternatives or actions)


def run(count=32, max_actions=300):
    summaries = []
    missing = Counter()
    pages = Counter()
    unoffered = Counter()
    session = GridPolicySession()
    for seed in range(count):
        frame = session.reset(seed)
        actions = []
        partial = None
        no_event_terms = None
        rng = Random(seed+8384)
        while True:
            if frame.done:
                reason = "terminal"
                break
            v = frame.state.vector
            pages[(frame.page, SCREEN[int(v[6])], bool(v[7]))] += 1
            if frame.policy_mask is None and partial is None:
                partial = dict(step=len(actions), **describe(frame))
            for block in SCHEMA["extra_blocks"]:
                if not v[block["offset"]]:
                    missing[block["name"]] += 1
            if int(v[6]) == 1 and not v[7] and not v[2968]:
                unoffered[EVENT.get(int(v[9]),"UNRECOGNIZED")] += 1
                if no_event_terms is None:
                    no_event_terms = dict(step=len(actions), **describe(frame))
            candidates = [a for a,legal in enumerate(frame.supported_actions) if legal]
            if frame.policy_mask is not None and tuple(frame.policy_mask) != tuple(frame.supported_actions):
                raise ValueError("Full mask and exposed actions disagree")
            if not candidates:
                reason = "no_supported_action"
                break
            if len(actions) >= max_actions:
                reason = "cap"
                break
            action = choose(candidates, rng)
            try:
                next_frame = session.step(action, frame_id=frame.frame_id, action_version=frame.action_version)
            except Exception as err:
                reason = "runtime_error"
                exception = dict(type=type(err).__name__, message=str(err), attempted_action=action)
                break
            if len(next_frame.state.vector) != 3118 or len(next_frame.supported_actions) != 189:
                raise ValueError("Invalid policy dimensions")
            frame = next_frame
            actions.append(action)
        row = dict(seed=seed, actions=actions, first_partial_mask=partial, first_unknown_event_terms=no_event_terms,
                   reason=reason, last=describe(frame))
        if reason == "no_supported_action" and frame.page == "REWARD_UNVERIFIED":
            # Replay the private read-only admission check after this trajectory ends.
            # Neither kernel options nor diagnoses are exposed to the actor.
            packet = session.delegate._provider.peek()
            try:
                read_rows(packet)
            except Unsupported as err:
                cause = str(err)
            else:
                cause = "view_construction_check"
            row["reward_audit_only"] = dict(cause=cause, held_relics=list(packet.relic_ids),
                                           room_wire=int(packet.base[8]), event=EVENT.get(int(packet.base[9])))
        if reason == "runtime_error":
            row["exception"] = exception
        summaries.append(row)
    return dict(kind="A20 supported-action diagnostic, not an evaluation policy or model performance",
                seeds=[0,count-1], action_cap=max_actions, training_eligible=False,
                reason_counts=dict(Counter(x["reason"] for x in summaries)),
                unknown_extra_groups=missing, unknown_event_price_frames=unoffered,
                public_page_counts=[dict(page=k[0],screen=k[1],in_battle=k[2],frames=v)
                                    for k,v in sorted(pages.items())], runs=summaries,
                sources={p.name:sha256(p.read_bytes()).hexdigest() for p in
                         [HERE/"session.py",Path(__file__),HERE.parent/"policy_composed"/"current.py"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    result = run()
    if args.output:
        with args.output.open("x") as file:
            json.dump(result,file,indent=2)
            file.write("\n")
    print(result["reason_counts"],result["unknown_event_price_frames"])
