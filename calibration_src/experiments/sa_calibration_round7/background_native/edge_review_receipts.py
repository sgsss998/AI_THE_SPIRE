"""Export the five original control checks as compact, independently reviewable receipts."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from .adjudicate import read, rows, write_json
from .compare_reobserved_combat import verify_frame
from .offscreen_probe import RETAIL, digest


CASES = {
    "NEOW_PREVIEW_CANCEL": (153, 4, "key CANCEL"),
    "SHRINE_PURGE_CANCEL": (260, 67, "key CANCEL"),
    "CAMPFIRE_GRID_CANCEL": (260, 74, "key CANCEL"),
    "CAMPFIRE_PREVIEW_CANCEL": (260, 75, "key CANCEL"),
    "BOSS_CHEST_DIRECT_PROCEED": (334, 286, "proceed"),
}


def cards(items):
    return [
        {"instance": sha256(card["uuid"].encode()).hexdigest(), "card": card["id"], "upgrades": card["upgrades"]}
        for card in items
    ]


def original_frame(snap, capture):
    raw = snap["raw"]
    game = raw["game_state"]
    screen = game["screen_state"]
    ui = capture.payload["public_ui"]
    legal = capture.payload["independent_legal_actions"]
    detail = {}
    if game["screen_type"] == "GRID":
        detail = {field: screen[field] for field in ("confirm_up", "for_upgrade", "for_purge", "num_cards")}
        detail.update(choices=cards(screen["cards"]), selected=cards(screen["selected_cards"]),
                      cancel_button_hidden=ui.get("visible_controls_v1", {}).get("upgrade_preview_cancel_hidden"))
    elif game["screen_type"] == "REST":
        detail = {"options": screen["rest_options"], "has_rested": screen["has_rested"]}
    elif game["screen_type"] == "CHEST":
        detail = {"chest_type": screen["chest_type"], "chest_open": screen["chest_open"]}
    elif game["screen_type"] == "MAP":
        detail = {"current_node": screen["current_node"], "next_nodes": screen["next_nodes"],
                  "dismissable": ui["fields"]["dismissable"]}
    return {
        "frame_digest": snap["raw_hash"],
        "native_record_sequence": raw["capture_alignment"]["native_record_sequence"],
        "stable": capture.payload["stable_decision"],
        "admissible": legal["boundary"]["admissible"],
        "unknown_domains": legal["unknown_domains"],
        "act": game["act"],
        "floor": game["floor"],
        "room": game["room_type"],
        "screen": game["screen_type"],
        "commands": raw["available_commands"],
        "deck": cards(game["deck"]),
        "details": detail,
    }


def export(directory, command_parent):
    summary = read(directory / "SUMMARY.json")
    receipts = []
    for name, (inputs, index, command) in CASES.items():
        original = directory / f"ORIGINAL_EDGE_{name}.json"
        branch = read(original)
        compared = read(directory / f"EDGE_VERIFIED_{name}.json")
        (initial, before), (operation, after) = branch["states"]
        assert initial is None and operation == command and branch["steps"] == index - 1
        assert branch["original_game"] == RETAIL and branch["status"] == "verified"
        assert compared["candidate"] == summary["candidate"] and compared["source"] == digest(original)
        assert compared["original_source_sha256"] == branch["original_source_sha256"]
        assert compared["index"] == index and before["session"] == after["session"]

        log = command_parent / Path(before["session"]).name / "commands.jsonl"
        assert digest(log) == branch["commands_sha256"]
        issued = [row for row in rows(log) if row["command"] != "state"]
        assert issued[-1]["command"] == command and issued[-1]["phase"] == index - 1
        frames = [original_frame(snap, verify_frame(branch["original_records"], snap)) for snap in (before, after)]
        assert all(frame["stable"] and frame["admissible"] for frame in frames)
        assert frames[0]["native_record_sequence"] < frames[1]["native_record_sequence"]
        assert frames[0]["deck"] == frames[1]["deck"]
        (outcome,) = compared["outcome"]
        assert outcome["original_input"] == command and not outcome["differences"]
        receipts.append({
            "case": name, "original_journal_length": inputs, "decision": index, "command": command,
            "original_excerpt_sha256": compared["source"], "original_trace_sha256": branch["original_source_sha256"],
            "original_command_log_sha256": branch["commands_sha256"], "issued_command": issued[-1],
            "before": frames[0], "after": frames[1],
            "candidate_before_legal": compared["legal"], "candidate_after": outcome,
        })
    return {
        "candidate": summary["candidate"], "original_game_sha256": RETAIL,
        "evidence_scope": "One witnessed input per scene. Deck instance digests preserve the original order.",
        "accepted_decisions": summary["verified"], "development_decisions": summary["out_of"],
        "formal_accepted": 0,
        "receipts": receipts,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("command_parent", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_json(args.output, export(args.directory, args.command_parent))


if __name__ == "__main__":
    main()
