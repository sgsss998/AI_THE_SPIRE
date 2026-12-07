"""Read and verify original combat cursor controls between model decisions."""

import json
from pathlib import Path


DROP_CARD = "key DROP_CARD"
CANCEL_TARGET = "click right 960 540 1"
FLAGS = ("enabled", "cached_disabled", "dragging_card", "targeting_card")


def captured_controls(capture):
    return capture.get("public_ui", {}).get("visible_controls_v1", {}).get("end_turn")


def operation(raw, capture):
    game = raw.get("game_state", {})
    flags = captured_controls(capture)
    if (not raw.get("ready_for_command") or game.get("screen_type") != "NONE"
            or capture.get("stable_combat") is not True or not flags
            or any(type(flags.get(flag)) is not bool for flag in FLAGS)
            or not flags["enabled"] or "end" not in raw["available_commands"]):
        return None
    if flags["dragging_card"] and not flags["targeting_card"] and "key" in raw["available_commands"]:
        return DROP_CARD
    if flags["targeting_card"] and not flags["dragging_card"] and "click" in raw["available_commands"]:
        return CANCEL_TARGET
    return None


def verifies(command, before, after, pre, post):
    if (before["session"] != after["session"] or before["sequence"] >= after["sequence"]
            or before["raw"]["game_state"] != after["raw"]["game_state"]
            or operation(before["raw"], pre) != command
            or post.get("stable_combat") is not True or not after["raw"]["ready_for_command"]):
        return False
    flags = captured_controls(post)
    return bool(flags and flags.get("enabled") is True and flags.get("cached_disabled") is False
                and flags.get("dragging_card") is False and flags.get("targeting_card") is False
                and "end" in after["raw"]["available_commands"])


class CursorObserver:
    """Read the current native record as the original process appends it."""

    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.offset = 0
        self.path = None
        self.latest = None

    def read(self, snapshot):
        tag = snapshot["raw"].get("capture_alignment", {})
        session = tag.get("native_session")
        if not session or Path(session).name != session or tag.get("status") != "recorded_equal":
            raise ValueError("Combat cursor requires a bound original capture")
        path = self.folder / session / "native_oracle.jsonl"
        if self.path != path:
            self.path, self.offset = path, 0
            self.latest = None
        if self.latest and self.latest[0] == tag["capture_id"]:
            return self.latest[1]
        with path.open("rb") as stream:
            stream.seek(self.offset)
            for line in stream:
                if not line.endswith(b"\n"):
                    break
                self.offset += len(line)
                record = json.loads(line)
                if record["seq"] > tag["native_record_sequence"]:
                    raise ValueError("Original combat capture was skipped")
                if record["seq"] == tag["native_record_sequence"]:
                    data = record["data"]
                    if (record["kind"] != "native_capture" or record["session"] != session
                            or data["capture_id"] != tag["capture_id"]
                            or data["capture_status"] != "recorded_equal"):
                        raise ValueError("Original combat cursor capture does not bind")
                    self.latest = (tag["capture_id"], data["post"])
                    return data["post"]
        raise ValueError("Original combat cursor capture is missing")
