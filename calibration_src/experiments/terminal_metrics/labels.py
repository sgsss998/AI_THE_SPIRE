"""Classify accepted A20 simulator steps for evaluation, independently of reward weights."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Outcome:
    stage: str
    terminated: bool
    truncated: bool
    act3_cleared_this_step: bool
    heart_killed_this_step: bool
    engine_floor: int
    native_summary_floor: int | None


ACT3_BOSSES = {"AWAKENED_ONE", "TIME_EATER", "DONU_AND_DECA"}


def validate_point(point):
    if any(type(point[k]) is not bool for k in ("done", "won", "in_battle")):
        raise ValueError("Expected observed simulator outcome flags")
    if any(type(point[k]) is not int for k in ("floor", "act", "steps", "legal_count", "hp")):
        raise ValueError("Missing integral simulator context")
    if not isinstance(point["room"], str) or not isinstance(point["encounter"], str):
        raise ValueError("Missing room or encounter")
    if not 1 <= point["act"] <= 4 or point["floor"] < 0 or point["hp"] < 0:
        raise ValueError("Impossible simulator context")
    if (point["won"] and not point["done"]) or (point["done"] and point["legal_count"]):
        raise ValueError("Outcome and simulator legal actions disagree")


def classify(before, after, *, cut_short=False):
    if type(cut_short) is not bool:
        raise ValueError("cut_short must be an explicit boolean")
    validate_point(before)
    validate_point(after)
    if before["done"] or after["steps"] != before["steps"] + 1:
        raise ValueError("Expected one accepted decision following a live frame")
    ended = after["done"]
    if ended and cut_short:
        raise ValueError("Cannot count an observed game outcome as a cutoff")

    floor = after["floor"]
    act3_win = after["act"] == 3 and after["won"]
    entered_act4 = before["act"] == 3 and after["act"] == 4
    act3_clear = act3_win or entered_act4
    if act3_clear and not (
        before["act"] == 3 and before["room"] == "BOSS" and before["in_battle"]
        and before["encounter"] in ACT3_BOSSES and before["floor"] == 51 and floor == 52
    ):
        raise ValueError("Missing A20 second boss transition")
    if not ended:
        stage = "cutoff" if cut_short else "ongoing"
        return Outcome(stage, False, cut_short, act3_clear, False, floor, None)
    if after["won"] and after["act"] not in (3, 4):
        raise ValueError("Unreviewed win condition")
    heart = after["won"] and after["act"] == 4
    if heart and not (
        before["in_battle"] and before["act"] == 4 and before["room"] == "BOSS"
        and before["encounter"] == "THE_HEART" and before["floor"] == floor and not after["in_battle"]
    ):
        raise ValueError("Missing live Corrupt Heart victory transition")
    stage = "heart_win" if heart else "act3_win" if act3_win else "loss"
    return Outcome(stage, True, False, act3_clear, heart, floor, floor + int(heart))
