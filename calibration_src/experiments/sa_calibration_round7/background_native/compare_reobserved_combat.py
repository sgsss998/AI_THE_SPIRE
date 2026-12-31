"""Compare independently reacquired controls without replacing the sealed original."""

import argparse
from importlib import import_module
from pathlib import Path

from silent_env.native_compare import json_hash, verify_capture_record

from ..seven_runner import geometry, native, native_retail as retail
from . import cursor_controls, known_peer, original_visible_menu as menu
from .adjudicate import read, rows, write_json
from .offscreen_probe import RETAIL, digest


def verify_frame(captures, frame):
    tag = frame["raw"]["capture_alignment"]
    scope = dict(native_session=tag["native_session"], native_after_sequence=0,
                 native_through_sequence=tag["native_record_sequence"],
                 bridge_session=frame["session"], bridge_sequence=frame["sequence"])
    return verify_capture_record(captures[tag["capture_id"]], bridge_row=frame, scope=scope)


def settled_cursor_frame(directory, captures, checked, original_before):
    branch = read(directory / "end_turn_branch.json")
    if branch["status"] != "ended_with_original_key" or branch["verified_steps"] != checked:
        raise ValueError("Original cursor branch does not match the verified prefix")
    frames = []
    for raw in branch["snapshots"]:
        tag = raw["capture_alignment"]
        frames.append(dict(raw=raw, session="cursor:" + tag["native_session"],
                           sequence=tag["native_record_sequence"], raw_hash=json_hash(raw)))
    initial, released, ended = frames
    pre, post, next_turn = (verify_frame(captures, frame) for frame in frames)
    sent = [row["command"] for row in rows(directory / "commands.jsonl") if row["command"] != "state"]
    operation, end_key = sent[-2:]
    if (end_key != "key END_TURN"
            or not cursor_controls.verifies(operation, initial, released, pre.payload, post.payload)
            or not next_turn.payload["stable_combat"]
            or next_turn.payload["turn"] != post.payload["turn"] + 1):
        raise ValueError("Original cursor input did not release the same decision and end its turn")
    if known_peer.project(released["raw"]) != known_peer.project(original_before["raw"]):
        raise ValueError("Released original combat does not match the archived decision")
    evidence = menu.extract(released["raw"], post.payload)
    if not evidence or evidence["gaps"] or not any(a["type"] == "end" for a in evidence["actions"]):
        raise ValueError("Released original combat has an unverified action menu")
    return released, post, evidence


def verify_released_cursors(directory, captured_files, frames, checked, captures):
    if "cursor_receipts.jsonl" not in captured_files:
        return
    if "commands.jsonl" not in captured_files:
        raise ValueError("Original cursor releases have no sealed input log")
    receipts = rows(directory / "cursor_receipts.jsonl")
    issued = {(r["phase"] + 1, r["command"]) for r in rows(directory / "commands.jsonl")}
    seen = set()
    for record in receipts:
        index = record["index"]
        if type(index) is not int or index <= 0 or index in seen:
            raise ValueError("Invalid or repeated original cursor decision")
        seen.add(index)
        if index > checked:
            continue
        before, after = record["before"], record["after"]
        before_capture, after_capture = (verify_frame(captures, frame) for frame in (before, after))
        if (before["index"] != index or after != frames[index - 1]
                or (index, record["command"]) not in issued
                or not cursor_controls.verifies(record["command"], before, after,
                                                before_capture.payload, after_capture.payload)):
            raise ValueError("Cursor release changed or did not bind the same original decision")


def load_reobserved(directory, journal, trace_sha256):
    manifest = read(directory / "CONTROL_SEAL.json")
    if manifest["original_game"] != RETAIL or manifest["original_trace_sha256"] != trace_sha256:
        raise ValueError("The reobservation uses a different original or action trace")
    for name, expected in manifest["original_files"].items():
        file = (directory / name).resolve()
        if not file.is_relative_to(directory.resolve()) or digest(file) != expected:
            raise ValueError("Reobserved source content changed: " + name)

    frames = rows(directory / "aligned_controls.jsonl")
    checked = manifest["verified_steps"]
    if (not 0 < checked <= len(journal) or checked > len(frames)
            or [frame["index"] for frame in frames[:checked]] != list(range(1, checked + 1))):
        raise ValueError("The reobservation lacks a continuous verified prefix")

    captures = {}
    for path in sorted((directory / "native").glob("*/native_oracle.jsonl")):
        for record in rows(path):
            if record["kind"] != "native_capture":
                continue
            key = record["data"]["capture_id"]
            if key in captures:
                raise ValueError("The observer reused a capture identity")
            captures[key] = record

    verify_released_cursors(directory, manifest["original_files"], frames, checked, captures)
    result = {}
    for old, frame in zip(journal[:checked], frames[:checked], strict=True):
        raw = frame["raw"]
        if raw["game_state"]["screen_type"] not in (
            "NONE", "COMBAT_REWARD", "CARD_REWARD", "REST", "EVENT", "SHOP_ROOM", "SHOP_SCREEN", "MAP"
        ):
            continue
        expected = known_peer.project(old["before"]["raw"])
        actual = known_peer.project(raw)
        difference, stale = known_peer.split_cache_difference(expected, actual)
        if difference or stale:
            continue
        capture = verify_frame(captures, frame)
        evidence = menu.extract(raw, capture.payload)
        if evidence is not None:
            result[old["index"]] = (frame, capture, evidence)
    if manifest["status"] == "ended_with_original_key" and checked < len(journal):
        if not {"end_turn_branch.json", "commands.jsonl"} <= set(manifest["original_files"]):
            raise ValueError("Original cursor branch inputs are missing their hashes")
        record = journal[checked]
        result[record["index"]] = settled_cursor_frame(directory, captures, checked, record["before"])
    return manifest, result


def compare(archive, directory, edition, baseline):
    from experiments.sa_calibration_round3.fresh import replay as original

    runtime = import_module(edition)
    signature = geometry.signature(runtime)
    if baseline["signature"] != signature.metadata():
        raise ValueError("The original baseline uses a different simulator interface")
    journal, calls, metadata = native.check_original(archive, False)
    trace = metadata["journal_sha256"]
    if baseline["journal_sha256"] != trace:
        raise ValueError("The baseline uses a different original log")
    manifest, controls = load_reobserved(directory, journal, trace)
    for snap, capture, _ in controls.values():
        key = snap["session"], snap["sequence"]
        if key in original.NATIVE:
            raise ValueError("Reobserved packet collides with the sealed original")
        original.NATIVE[key] = capture.payload
    old_gaps = {gap["index"]: gap for gap in baseline["original_action_coverage"]["gaps"]}
    for row in journal:
        snap = row["before"]
        native_menu = native.native_hand_actions(snap, original.NATIVE[snap["session"], snap["sequence"]], row["legal"])
        if native_menu is not None:
            row["legal"] = native_menu

    findings = []

    def inspect(frame, engine, row):
        index = row["index"]
        if index not in controls or index not in old_gaps:
            return {}
        snap, capture, evidence = controls[index]
        old = baseline["rows"][index - 1]["action_review"]
        if snap["raw"]["game_state"]["screen_type"] == "MAP":
            # The sealed journal identifies which original room can be
            # revisited. The fresh capture independently checks all buttons.
            scope = old.get("map_return_scope")
            if scope not in {"pending_prize", "shop_with_remaining_choices", "unopened_chest"} or evidence["gaps"]:
                return {}
            if not any(item["type"] == "return" for item in evidence["actions"]):
                return {}
            if not menu.discard_only_belt_complete(capture.payload, evidence["actions"], evidence["domains"]):
                return {}
            evidence = dict(evidence, complete_screen=scope)
        original_row = dict(row, before=snap)
        result = menu.compare_candidate(evidence, original_row, frame, engine, retail.original_action)
        covered = set(evidence["domains"]) & set(old_gaps[index].get("unproved_domains", ()))
        if not covered:
            return {}
        oracle = capture.payload["independent_legal_actions"]
        domains = (menu.DECISION_DOMAINS if evidence.get("complete_screen")
                   else (set(oracle["known_domains"]) - set(oracle["unknown_domains"])) | set(evidence["domains"]))
        remaining = sorted((menu.DECISION_DOMAINS - domains) | set(evidence.get("disputed_domains", ())))
        matches = not (result["missing"] or result["extra"] or result["unbound"])
        complete = (matches and not remaining and oracle["boundary"]["admissible"]
                    and result["full_candidate_mask"]
                    and not any(old[key] for key in ("missing", "unbound", "unmatched_model_actions"))
                    and not old_gaps[index]["discrepancy"])
        findings.append(dict(index=index, original_raw_sha256=snap["raw_hash"],
                             native_capture_id=capture.evidence["capture_id"], domains=sorted(covered),
                             remaining=remaining, matches=matches, complete=complete, comparison=result))
        return {}

    with runtime.geometry.for_runtime(runtime), runtime.geometry.using(signature):
        replay, _ = retail.wall.retail_replay(journal, calls, seed=metadata["seed"], session_factory=runtime.make_session,
                                             compare_frame=lambda *_: {}, engine_factory=runtime.make_engine,
                                             inspect_before=inspect, map_input=retail.original_action)
    if replay["stop"] or replay["completed_inputs"] != len(journal):
        raise ValueError("The fixed candidate could not replay the source trace: " + repr(replay["stop"]))

    return dict(original_trace_sha256=trace, control_seal_sha256=digest(directory / "CONTROL_SEAL.json"),
                edition=edition, state_sha256=signature.state_sha256,
                reobserved_status=manifest["status"], verified_prefix=manifest["verified_steps"],
                usable_combat_captures=len(controls), comparisons=findings,
                matched_decisions=sum(r["matches"] for r in findings),
                additional_complete_decisions=sum(r["complete"] for r in findings),
                official_holdout=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("reobserved", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--edition", required=True)
    args = parser.parse_args()
    result = compare(args.archive, args.reobserved, args.edition, read(args.baseline))
    write_json(args.output, result)
    print(result["verified_prefix"], result["matched_decisions"], result["additional_complete_decisions"])
