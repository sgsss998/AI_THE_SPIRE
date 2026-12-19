"""Compare the current Gym output with independently established player visibility."""

from argparse import ArgumentParser
from copy import deepcopy
from dataclasses import replace
from importlib import import_module
import inspect
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from experiments.match_play193.board import read_board
from experiments.match_play193.hidden import BUILD, PIN
from experiments.policy_event_integration.session import load_extension
from experiments.sa_calibration_round3.fresh import replay as original_view
from ..combat_edges.last_stops.choices.session import cards
from ..death_family.thief_rewards.observation.build import build
from ..match_board.observation import faces
from ..seven_runner import geometry, native, native_retail
from .adjudicate import read, write_json
from .offscreen_probe import HERE, ROOT, digest


EDITION = "experiments.sa_calibration_round7.shop_door.treasure_map_edition"
WORDS = (0x1494c0edfc834609, 0x3489fecb602ae147)
DOME = HERE.parent / "dome"
MATCH_RENDER = ROOT / "experiments/match_retail193/SAME_SEED.json"
SETUP = HERE.parent / "development_pairs/registered_setup_optional"


def reset(runtime, seed, words=WORDS, pitch=True):
    env = runtime.SilentA20(process_master="visible-contract-development")
    obs, info = env.reset(seed=seed, options={"process_words": words, "shop_pitch": pitch})
    return env, obs, info


def advance(env, actions):
    for i, action in enumerate(actions, 1):
        if not env.action_masks()[action]:
            raise ValueError(f"Prefix stopped at input {i}, {env.frame.page}, action {action}")
        obs, _, end, truncated, info = env.step(action)
        if end or truncated:
            raise ValueError(f"Unexpected terminal during prefix at input {i}")
    return obs, info


def retained_output(env, obs, info):
    assert np.array_equal(obs, np.asarray(env.frame.state.vector, dtype=np.float32))
    assert np.array_equal(info["action_mask"], env.action_masks())
    actions = np.flatnonzero(info["action_mask"]).tolist()
    raw = env.engine._source._current
    # Compare the resolved physical coordinates as well as enabled policy IDs.
    bindings = [(item.policy_id, item.simulator_id, item.operation)
                for item in raw.bindings if item.policy_id in actions]
    if env.frame.page == "MATCH_BOARD":
        board = read_board(raw, int(env.frame.state.vector[326]))
        bindings = [(aid, cell, "board_cell") for aid, cell in board.bindings().items() if aid in actions]
    return obs.copy(), dict(page=env.frame.page, actions=actions, bindings=bindings), deepcopy(info)


def compare_pair(left, right):
    a, public_a, info_a = left
    b, public_b, info_b = right
    assert public_a == public_b and a.shape == b.shape
    changes = [dict(index=int(i), before=float(a[i]), after=float(b[i]))
               for i in np.flatnonzero(a != b)]
    changed_info = [key for key in sorted(set(info_a) | set(info_b))
                    if key != "action_mask" and info_a.get(key) != info_b.get(key)]
    return dict(page=public_a["page"], actions=public_a["actions"], same_bindings=True,
                raw_bindings_compared=len(public_a["bindings"]), changed_observation=changes,
                changed_info=changed_info)


def process_pair(runtime):
    trials = []
    for words in (WORDS, (WORDS[0] ^ 1, WORDS[1])):
        env, obs, info = reset(runtime, 91, words)
        start = retained_output(env, obs, info)
        after = retained_output(env, *advance(env, [110]))
        trials.append((start, after))
    checks = [compare_pair(*pair) for pair in zip(*trials, strict=True)]
    assert all(row["changed_observation"] and "process_current" in row["changed_info"] for row in checks)
    return dict(external_game_facts_held_fixed=True, reset=checks[0], step=checks[1])


def change_before_capture(env, action, change):
    source = env.engine._source
    capture = source._capture
    calls = []

    def first_capture():
        if not calls:
            calls.append(change(source._env))
        return capture()

    source._capture = first_capture
    try:
        obs, info = advance(env, [action])
    finally:
        del source._capture
    (changed,) = calls
    return retained_output(env, obs, info), changed


def dome_pair(runtime, fixture):
    record = read(DOME / "RESULT.json")
    seed, prefix = record["seed"], record["initial_prefix"]
    results = []
    for roll in (0, 99):
        env, _, _ = reset(runtime, seed)
        advance(env, prefix[:-1])
        results.append(change_before_capture(env, prefix[-1], lambda backend: fixture.prepare(backend, roll)))
    pair = compare_pair(results[0][0], results[1][0])
    assert results[0][1] != results[1][1]
    origin = read(DOME / "ORIGINAL.json")
    assert origin["native_move_counts"] == {"1": 30, "4": 70}
    return dict(**pair, hidden_moves_differ=True, original_sha256=digest(DOME / "ORIGINAL.json"))


def draw_pair(runtime, fixture, journal, capture):
    seed = journal[0]["before"]["raw"]["game_state"]["seed"] % (1 << 64)
    inputs = [110, 110, 111, 110, 110]
    assert [row["aid"] for row in journal[:len(inputs)]] == inputs
    branch = []
    for swap in (False, True):
        env, _, _ = reset(runtime, seed)
        advance(env, inputs[:-1])
        branch.append(change_before_capture(env, inputs[-1], lambda backend: fixture.reorder(backend, swap)))
        assert env.frame.state.vector[3] == 1
        if not swap:
            negative = visible_field_control(runtime, env, capture)
    pair = compare_pair(branch[0][0], branch[1][0])
    assert branch[0][1][:2] != branch[1][1][:2]
    a, b = (entry[0][0] for entry in branch)
    assert np.array_equal(a[1313:1441], b[1313:1441])
    return dict(**pair, same_public_draw_multiset=True, hidden_top_changed=True), negative


def match_pair(runtime):
    original = read(MATCH_RENDER)
    assert original["covered_all"]
    prefix = original["paired"][0]["prefix"]
    route_problem = gym_prefix_problem(runtime, prefix)
    branches = []
    for swap in (False, True):
        env, _, _ = reset(runtime, 10)
        frame = env.frame
        for action in prefix:
            frame = native_retail.wall.step(env.session, frame, action)
        env.read(frame)
        before = faces(env.engine, env.frame)
        if swap:
            load_extension(BUILD, PIN).swap_unseen(env.engine._source._env, 0, 1)
        hidden = faces(env.engine, env.frame)
        assert len(hidden) == 24 and hidden[:4] == (before[2:4] + before[:2] if swap else before[:4])
        pre = retained_output(env, *advance(env, [110, 110]))
        assert env.frame.page == "MATCH_BOARD"
        post = retained_output(env, *advance(env, [110]))
        assert int(post[0][323]) == hidden[0]
        branches.append((pre, post))
    hidden, revealed = [compare_pair(*pair) for pair in zip(*branches, strict=True)]
    assert any(change["index"] == 323 for change in revealed["changed_observation"])
    return dict(unrevealed=hidden, first_flip=revealed, original_sha256=digest(MATCH_RENDER),
                first_full_gym_prefix_issue=route_problem,
                paired_preparation="Replay the fixture prefix through the candidate session, then use Gym read and step.")


def gym_prefix_problem(runtime, actions):
    env, _, _ = reset(runtime, 10)
    read_frame = env.read
    last_frame = None

    def read_with_address(frame):
        nonlocal last_frame
        last_frame = frame
        return read_frame(frame)

    env.read = read_with_address
    for index, action in enumerate(actions, 1):
        try:
            advance(env, [action])
        except ValueError as error:
            return dict(index=index, action=action, prior_page=env.frame.page, error=str(error),
                        reported=[row["kind"] for row in env.module.checks.audit_frame(last_frame)] if last_frame else [])
    return None


def known_top_control(runtime):
    fixture = read(SETUP / "CASE_738.json")
    job = fixture["job"]
    process = job["process_rng"]
    env, _, _ = reset(runtime, job["seed"], tuple(process["initial_words"]), process["shop_pitch"])
    advance(env, fixture["prefix"])
    assert env.frame.page == "SETUP_HAND"
    hand, _, draw, *_ = cards(env.engine)
    witness = read(SETUP / "RETAIL_738_-1.json")
    signed = read(SETUP / "PAIR_738_-1.json")
    assert signed["retail"] == digest(SETUP / "RETAIL_738_-1.json")
    actions = [row["action"] for row in signed["states"][1:-1]]
    before_confirm = next(row for row in witness["rows"] if row["command"] == "confirm")
    (selected,) = before_confirm["witness"]["selected"]
    original_top = witness["rows"][-1]["witness"]["draw"][-1]
    assert selected[:3] == original_top[:3]
    chosen = next(card for card, original in zip(hand, witness["rows"][1]["witness"]["hand"], strict=True)
                  if original[0] == selected[0])
    obs, _ = advance(env, actions)
    hand_after, _, draw_after, *_ = cards(env.engine)
    assert [row[1] for row in draw_after] == [row[1] for row in draw] + [chosen[1]]
    assert not any(row[1] == chosen[1] for row in hand_after)
    assert tuple(obs[3118:3121]) == (chosen[0], chosen[2], 2)
    return dict(revealed_by_player_choice=True, card=original_top[1], level=int(chosen[2]),
                output_indices=[3118, 3119, 3120], original_sha256=signed["retail"])


def visible_field_control(runtime, env, original_snapshot):
    compar = native_retail.make_comparator(runtime.interface_signature().metadata())
    frame, engine = env.frame, env.engine
    with runtime.geometry.for_runtime(runtime), runtime.geometry.using(geometry.signature(runtime)):
        baseline = compar(engine, frame, original_snapshot)
        vector = frame.state.vector
        corrupt = replace(frame, state=replace(frame.state, vector=(0, *vector[1:])))
        negative = compar(engine, corrupt, original_snapshot)
    assert not baseline and "resources" in negative
    return {"untouched_checked_fields_match": True, "set_visible_hp_to_missing_sentinel_reports": sorted(negative)}


def same_name_grid_control(runtime, archive):
    journal, _, meta = native.check_original(archive, False)
    snapshot = journal[2]["before"]
    game = snapshot["raw"]["game_state"]
    assert game["screen_type"] == "GRID" and game["floor"] == 0 and game["screen_state"]["for_upgrade"]
    deck = [card["uuid"] for card in game["deck"]]
    choices = game["screen_state"]["cards"]
    original_positions = [deck.index(card["uuid"]) for card in choices]
    first, second = [i for i, card in enumerate(choices) if card["id"] == "Strike_G"][:2]
    assert first != second and choices[first]["upgrades"] == choices[second]["upgrades"] == 0

    executions = []
    for slot in (first, second):
        env, _, _ = reset(runtime, meta["seed"])
        advance(env, [110, 110])
        frame = env.frame
        legal = np.flatnonzero(env.action_masks()).tolist()
        assert legal == list(range(110, 110 + len(choices)))
        model_positions = [int(frame.state.vector[2684 + i]) - 203 for i in range(len(choices))]
        assert model_positions == original_positions
        swapped = model_positions.copy()
        swapped[first], swapped[second] = swapped[second], swapped[first]
        differences = [i for i, (a, b) in enumerate(zip(original_positions, swapped, strict=True)) if a != b]
        assert differences == [first, second] and choices[first]["id"] == choices[second]["id"]
        before = original_view.model(frame, env.engine)["deck"]
        advance(env, [110 + slot, 172])
        after = original_view.model(env.frame, env.engine)["deck"]
        changed = [i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b]
        assert changed == [original_positions[slot]]
        executions.append({"action": 110 + slot, "deck_position": changed[0],
                           "card": choices[slot]["id"], "upgrade_level": after[changed[0]][1]})
    return dict(source_sha256=meta["journal_sha256"], same_mask_under_swapped_binding=True,
                incorrect_choice_slots=differences, original_positions=original_positions, executions=executions)


def native_report(runtime, archive):
    # Retain the historical internal comparator as a diagnostic baseline.
    with runtime.geometry.for_runtime(runtime), runtime.geometry.using(geometry.signature(runtime)):
        measured = native._paired(archive, runtime.__name__)
    coverage = measured["original_action_coverage"]
    assert measured["naturally_replayed"] and not measured["first_problem"]
    return dict(inputs=measured["original_inputs"], field_groups=measured["measured_fields"],
                action_evidence=coverage["verified_decisions"], binary_mask_comparison=True,
                same_player_visible_contract=False, passing_in_measured_scope=measured["passing_in_measured_scope"])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Sealed 116-input blank-seed development recording")
    parser.add_argument("output", type=Path)
    parser.add_argument("--neow-original", type=Path, required=True,
                        help="Sealed 153-input original recording with the opening upgrade grid")
    args = parser.parse_args()
    runtime = import_module(EDITION)
    api = runtime.SilentA20
    journal, _, meta = native.check_original(args.original, False)
    assert len(journal) == 116
    combat = journal[5]["before"]
    capture = original_view.NATIVE[combat["session"], combat["sequence"]]
    assert capture["stable_combat"] and combat["raw"]["game_state"]["screen_type"] == "NONE"
    assert all(item["id"] != "Frozen Eye" for item in combat["raw"]["game_state"]["relics"])
    cases = {"process_rng": process_pair(runtime)}
    print("process_rng", flush=True)
    with TemporaryDirectory(prefix="r7-visible-pairs-") as folder:
        draw = build(folder, HERE / "draw_order_pair.cpp", "_r7_visible_draw_pair")
        dome = build(folder, DOME / "pair.cpp", "_r7_dome_pair")
        cases["unrevealed_draw"], cases["visible_field_sentinel"] = draw_pair(runtime, draw, journal, combat)
        print("unrevealed_draw", flush=True)
        cases["runic_dome"] = dome_pair(runtime, dome)
        print("runic_dome", flush=True)
    cases["match_and_keep"] = match_pair(runtime)
    print("match_and_keep", flush=True)
    cases["known_draw_top"] = known_top_control(runtime)
    print("known_draw_top", flush=True)
    cases["same_name_grid_binding"] = same_name_grid_control(runtime, args.neow_original)
    print("same_name_grid_binding", flush=True)
    result = dict(candidate=runtime.interface_signature().state_sha256, episode_trace_sha256=meta["journal_sha256"],
                  gym={name: str(Path(inspect.getsourcefile(getattr(api, name))).relative_to(ROOT))
                       for name in ("reset", "step", "read", "info", "action_masks")},
                  cases=cases, native_replay=native_report(runtime, args.original), formal_accepted=0)
    write_json(args.output, result)


if __name__ == "__main__":
    main()
