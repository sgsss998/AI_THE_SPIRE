"""Compare two legal first actions using independent instances of the current Gym."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
from time import monotonic

from experiments.sa_calibration_round3.fresh import replay as original
from silent_env.observation import schema

from ..combat_edges.last_stops.choices.session import cards
from ..double_split.coordinates import decode
from ..seven_runner import native
from ..seven_runner.policy_replay import EDITION, PolicyReplay
from .adjudicate import write_json


MAX_ACTIONS = 18
END_TURN = 170
FRAME_FIELDS = ("floor", "act", "hp", "block", "energy", "turn", "hand", "enemies", "intents", "draw_count")


def candidate_state(policy):
    env = policy.env
    frame = policy.policy_frame(env.frame)
    vector = frame.state.vector
    summary = original.model(frame, env.engine)
    turn, energy, block = summary.get("turn_energy_block", (None, None, None))
    draw = []
    if vector[7]:
        names = env.engine._source._backend.CARD_IDS
        draw = [[names[code - 1], uid, level] for code, uid, level, *_ in cards(env.engine)[2]]
    return dict(floor=int(vector[3]), act=int(vector[4]), hp=int(vector[0]), turn=turn, energy=energy, block=block,
                hand=summary.get("hand"), enemies=summary.get("enemies"), intents=summary.get("enemy_intents"),
                draw_count=len(draw), draw=draw, done=frame.done, won=summary["won"], lost=summary["lost"],
                process=vector[3430:3439], mask=[i for i, enabled in enumerate(frame.policy_mask) if enabled])


def original_state(snap):
    game = snap["raw"]["game_state"]
    combat = game["combat_state"]
    intents = schema()["enums"]["Intent"]
    return dict(floor=game["floor"], act=game["act"], hp=game["current_hp"], block=combat["player"]["block"],
                energy=combat["player"]["energy"], turn=combat["turn"], hand=[original.card(c) for c in combat["hand"]],
                enemies=[[original.norm(m["id"]), m["current_hp"], m["max_hp"], m["block"]]
                         for m in combat["monsters"]],
                intents=[[original.norm(m["id"]), intents[m["intent"]] + 1]
                         for m in combat["monsters"] if m["current_hp"] > 0 and not m["is_gone"]],
                draw_count=len(combat["draw_pile"]))


def differences(expected, actual, fields):
    return {name: dict(expected=expected[name], actual=actual[name]) for name in fields
            if expected[name] != actual[name]}


def align(policy, snap, capture):
    candidate = candidate_state(policy)
    observed = original_state(snap)
    errors = differences(observed, candidate, FRAME_FIELDS)
    ordered = capture["public_ui"].get("visible_controls_v1", {}).get("draw_pile_bottom_to_top")
    if ordered is None:
        errors["draw"] = {"evidence": "original ordered draw pile unavailable"}
    elif [original.card(card) for card in ordered] != [[name, level] for name, _, level in candidate["draw"]]:
        errors["draw"] = dict(expected=[original.card(card) for card in ordered],
                              actual=[[name, level] for name, _, level in candidate["draw"]])
    return errors


def replay_seed(runtime, seed, prefix):
    policy = PolicyReplay(runtime)
    frame = policy.reset(seed)
    for action in prefix:
        frame, _ = policy.step(frame, action)
    return policy


def checkpoint(policy):
    data = candidate_state(policy)
    frame = policy.env.frame
    packet = policy.observations[frame.frame_id]
    return (packet["observation_sha256"], packet["action_objects"], data)


def continuation(policy):
    current = candidate_state(policy)
    if END_TURN not in current["mask"]:
        raise ValueError("The small combat preview reached a special selection")
    return next((slot for slot, (card, _) in enumerate(current["hand"])
                 if card == "Defend_G" and slot in current["mask"]), END_TURN)


def run_branch(policy, first):
    root = candidate_state(policy)
    started = monotonic()
    moves = [first]
    frame, _ = policy.step(policy.env.frame, first)
    after_first = candidate_state(policy)
    final = after_first
    for _ in range(MAX_ACTIONS - 1):
        if final["hand"] is None or final["done"] or final["turn"] != root["turn"]:
            break
        action = continuation(policy)
        moves.append(action)
        frame, _ = policy.step(frame, action)
        final = candidate_state(policy)
    if final["hand"] is not None and not final["done"] and final["turn"] == root["turn"]:
        raise ValueError("The preview exhausted its common decision budget")
    score = [int(not final["lost"]), final["hp"], -sum(m[1] for m in final["enemies"] or ())]
    return dict(first=first, moves=moves, first_result=after_first, result=final, score=score,
                predicted_next_top=final["draw"][-1] if final["draw"] else None,
                hp_lost=root["hp"] - final["hp"], elapsed=monotonic() - started)


def compare_branches(runtime, seed, prefix, first, second):
    if first == second:
        raise ValueError("Two distinct actions are required")
    begin = monotonic()
    left, right = (replay_seed(runtime, seed, prefix) for _ in range(2))
    root = checkpoint(left)
    if root != checkpoint(right) or any(a not in root[2]["mask"] for a in (first, second)):
        raise ValueError("The preview branches disagree at the starting decision")
    a = run_branch(left, first)
    if root != checkpoint(right):
        raise ValueError("The first branch mutated the idle branch")
    b = run_branch(right, second)
    rev_right, rev_left = (replay_seed(runtime, seed, prefix) for _ in range(2))
    for policy, record in ((rev_right, b), (rev_left, a)):
        if root != checkpoint(policy):
            raise ValueError("The reverse-order branch started at a different position")
        repeated = run_branch(policy, record["first"])
        if {k: x for k, x in repeated.items() if k != "elapsed"} != {
            k: x for k, x in record.items() if k != "elapsed"
        }:
            raise ValueError("Branch order changed a prediction")
    choice = max((a, b), key=lambda row: (*row["score"], -row["first"]))
    return dict(seed=seed, candidate=runtime.interface_signature().state_sha256,
                prefix=list(prefix), start=root[2], start_sha256=root[0], branches=[a, b],
                recommendation=choice["first"], selection_rule="survival, HP, least enemy HP, lowest action ID",
                continuation="play the first legal basic Defend until none is legal, then end the turn",
                elapsed=monotonic() - begin, isolated=True, reverse_order_reproduced=True,
                rng_basis="original seed and independently aligned draw order at the root",
                synthetic_process_randomness="same simulation state across branches; not an original fact")


def controls(policy):
    state = candidate_state(policy)
    hand = state["hand"] or []
    attack = next((aid for aid in state["mask"] if (coord := decode(aid)) is not None
                   and coord.kind == "play" and coord.target == 0 and hand[coord.item][0] == "Strike_G"), None)
    defend = next((slot for slot, (card, _) in enumerate(hand)
                   if card == "Defend_G" and slot in state["mask"]), None)
    return attack, defend


def historical(folder):
    runtime = import_module(EDITION)
    journal, _, meta = native.check_original(folder, False)
    if len(journal) != 116:
        raise ValueError("Expected the 116-input development archive")
    row = journal[5]
    snap = row["before"]
    prefix = [r["aid"] for r in journal[:5]]
    replay = replay_seed(runtime, meta["seed"], prefix)
    capture = original.NATIVE[snap["session"], snap["sequence"]]
    if errors := align(replay, snap, capture):
        raise ValueError(f"Original historical preview root differs: {errors}")
    attack, defend = controls(replay)
    result = compare_branches(runtime, meta["seed"], prefix, attack, defend)
    branch = next(b for b in result["branches"] if b["first"] == defend)
    if row["aid"] != defend:
        raise ValueError("Historically observed action does not bind to Defend")
    expected = branch["first_result"]
    actual = original_state(row["after"])
    result["historical"] = dict(
        original_trace_sha256=meta["journal_sha256"], decision=6, physical_command=row["command"],
        before_sha256=row["before"]["raw_hash"], after_sha256=row["after"]["raw_hash"],
        expected={k: expected[k] for k in FRAME_FIELDS}, actual=actual,
        comparison=differences(expected, actual, FRAME_FIELDS), observed_action=defend,
    )
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = historical(args.recording)
    write_json(args.output, result)
    print(result["recommendation"], result["historical"]["comparison"], flush=True)


if __name__ == "__main__":
    main()
