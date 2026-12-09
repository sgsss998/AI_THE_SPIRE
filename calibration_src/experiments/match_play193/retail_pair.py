"""Replay the same 24-step approach, dialogue, ten flips and exit using the rendered retail faces."""
from hashlib import sha256
import json
from pathlib import Path

from experiments.compact_silent_a20.choice_checks import match as check_resources
from experiments.match_play193.board import read_board
from experiments.match_play193.session import INTRO, RULES, PLAY, COMPLETE
from silent_env.action193 import choice_action

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def step(session, frame, aid):
    return session.step(aid, frame_id=frame.frame_id, action_version=frame.action_version)


def check_labels(raw, expected):
    game = raw["game_state"]
    assert raw["ready_for_command"] and game["screen_type"] == "EVENT"
    assert game["screen_state"]["event_id"] == "Match and Keep!"
    assert game["choice_list"] == [name.lower() for name in expected]
    assert [(o["choice_index"], o["disabled"]) for o in game["screen_state"]["options"]] == [
        (i, False) for i in range(len(expected))]
    assert all(not p["can_use"] and not p["can_discard"] for p in game["potions"])
    assert set(raw["available_commands"]) == {"choose", "key", "click", "wait", "state"}


def check_mask(session, frame, count):
    expected = tuple(choice_action(i) for i in range(count))
    assert frame.policy_mask == frame.supported_actions == session.real_action_mask(frame_id=frame.frame_id)
    assert tuple(i for i, allowed in enumerate(frame.policy_mask) if allowed) == expected


def pair(site, engine_factory, wrap):
    prefix = read(site/"prefix_summary.json")
    assert prefix["retail_event_reached"] and prefix["same_prefix_actions"] == prefix["diagnostic_actions"]
    assert not (site/"fixture_shrine_command_once").exists()
    engine = engine_factory()
    s = wrap(engine)
    f = s.reset(10)
    for aid in prefix["same_prefix_actions"]:
        f = step(s, f, aid)
    assert f.page == INTRO
    initial, _ = check_resources(site, "intro", f, engine)
    check_labels(initial["raw"], ["continue"])
    check_mask(s, f, 1)
    def snapshot(tag):
        return read(site/"fixture_control"/"observations"/tag/"bridge_snapshot.json")
    def advance(label, f, before):
        rec = read(site/("match_"+label+".json"))
        assert rec["status"] == "observed_transition" and rec["before"] == before
        assert rec["after"] == snapshot(label)
        return step(s, f, rec["action_id"]), rec
    f, _ = advance("rules", f, initial)
    rules, _ = check_resources(site, "rules", f, engine)
    assert f.page == RULES
    check_labels(rules["raw"], ["play"])
    check_mask(s, f, 1)
    f, _ = advance("board", f, rules)
    before, _ = check_resources(site, "board", f, engine)
    seen = {}
    evidence = []
    render_path = site/"match_render.jsonl"
    renders = {r["time_nanos"]: r for r in lines(render_path)}
    target_path = site/"flip_targets.jsonl"
    targets = lines(target_path)
    assert len(targets) == 10
    for i, r in enumerate(targets):
        v = f.state.vector
        board = read_board(engine._raw, 5-i//2)
        action = choice_action(r["wire_slot"])
        idx = r["physical"]
        assert v[326] == board.attempts == r["attempts"] and f.page == PLAY
        assert board.bindings()[action]-81 == idx
        labels = [seen.get(k,"card"+str(k)) for k in board.selectable]
        assert v[1769] == len(labels)
        check_labels(before["raw"], labels)
        check_mask(s, f, len(labels))
        exposed = [engine._source._backend.CARD_IDS[c-1] if c else None for c in board.card_ids]
        assert exposed == [seen.get(k) for k in range(12)]
        assert {j for j, enabled in enumerate(f.supported_actions) if enabled} == set(board.bindings())
        assert r["known_face"] == renders[r["original_face_nanos"]]["board"][idx]
        seen[idx] = r["known_face"]
        tag = f"flip_{1+i//2}_{1+i%2}"
        f, rec = advance(tag, f, before)
        assert (rec["action_id"], rec["request_id"]) == (action, r["request_id"])
        if i < 9:
            before, _ = check_resources(site, tag, f, engine)
            wire = int(f.state.vector[323+6*idx])
            assert wire and engine._source._backend.CARD_IDS[wire-1] == seen[idx]
        else:
            assert f.page == COMPLETE
            before, _ = check_resources(site, "settled_leave_button", f, engine)
            check_labels(before["raw"], ["leave"])
            check_mask(s, f, 1)
        evidence.append(dict(ordinal=i+1, action=action, physical=idx, face=seen[idx],
                             attempts_before=board.attempts, sequence_before=rec["before"]["sequence"]))
    f, _ = advance("leave", f, before)
    final, _ = check_resources(site, "leave", f, engine)
    assert f.state.vector[6] == 5 and final["raw"]["game_state"]["screen_type"] == "MAP"
    assert s.route_columns(frame_id=f.frame_id) == tuple(x["x"] for x in final["raw"]["game_state"]["screen_state"]["next_nodes"])
    return dict(site=site.name, approach=len(prefix["same_prefix_actions"]), revealed=evidence, unique=len(seen),
                map_sequence=final["sequence"], deck_after=int(f.state.vector[22]),
                map_cards_added=read(site/"match_outcome.json")["added_to_map_deck"],
                last_flip_sequence=rec["after"]["sequence"], settled_leave_sequence=before["sequence"],
                hashes={path.name:sha256(path.read_bytes()).hexdigest() for path in (render_path,target_path,site/"match_outcome.json")})
