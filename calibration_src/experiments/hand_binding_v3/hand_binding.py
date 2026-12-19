"""Experimental v3 HAND display positions in the v2 choice reference slots."""
from dataclasses import dataclass

from silent_env.observation import SCHEMA_SHA256, schema

STATE_VERSION = "silent-compact-state-v3-hand-binding-experiment"
V2_SHA = "d7913ccff6e4ff92d382e4d552a30a134bfcf873d6866ef4b73c661b46af1fe9"
HAND_TASKS = {"EXHAUST_MANY", "GAMBLE", "DISCARD", "RETAIN", "FORETHOUGHT_MANY"}


@dataclass(frozen=True)
class Layout:
    remaining: tuple[int, ...]
    selected: tuple[int, ...]

    def __post_init__(self):
        slots = self.remaining + self.selected
        if (len(slots) > 10 or any(type(i) is not int for i in slots)
                or sorted(slots) != list(range(len(slots)))):
            raise ValueError("Expected complete permutation of current hand backing slots")

    def ranks(self):
        # Row i addresses backing slot i. The signed value gives the
        # one-based index in the visible remaining (+) or selected (-) list.
        out = [0] * (len(self.remaining) + len(self.selected))
        for index, slot in enumerate(self.remaining, 1):
            out[slot] = index
        for index, slot in enumerate(self.selected, 1):
            out[slot] = -index
        return tuple(out)

    @classmethod
    def from_ranks(cls, ranks):
        if any(type(v) is not int or v == 0 or abs(v) > 10 for v in ranks):
            raise ValueError("Invalid signed display position")
        positions = sorted(range(len(ranks)), key=lambda i: abs(ranks[i]))
        result = cls(tuple(i for i in positions if ranks[i] > 0),
                     tuple(i for i in positions if ranks[i] < 0))
        if result.ranks() != tuple(ranks):
            raise ValueError("Missing or duplicate display position")
        return result

    def a146(self, action):
        if type(action) is int:
            if 110 <= action < 110 + len(self.remaining):
                return 81 + self.remaining[action - 110]
            if 179 <= action < 179 + len(self.selected):
                return 81 + self.selected[action - 179]
            if action == 172:
                return 145
        raise ValueError("Unknown HAND action")
        
    def advance(self, policy_action):
        if type(policy_action) is not int:
            raise ValueError("Integer action required")
        if 110 <= policy_action < 110 + len(self.remaining):
            index = policy_action - 110
            return Layout(self.remaining[:index] + self.remaining[index+1:],
                          self.selected + (self.remaining[index],))
        if 179 <= policy_action < 179 + len(self.selected):
            index = policy_action - 179
            return Layout(self.remaining + (self.selected[index],),
                          self.selected[:index] + self.selected[index+1:])
        raise ValueError("Not a current visible select/undo slot")

    @classmethod
    def from_overlay(cls, packet):
        battle = packet["public_snapshot"]["battle"]
        sel = battle["selection"]
        if sel.get("task") not in HAND_TASKS or "hand_display_order" not in sel:
            raise ValueError("Stable-slot HAND overlay packet required")
        order = tuple(sel["hand_display_order"])
        selected = tuple(sel["selected_hand_slots"])
        size = len(battle["hand"])
        if (len(order) != size or any(type(i) is not int for i in order)
                or sorted(order) != list(range(size)) or not set(selected) <= set(order)):
            raise ValueError("Incomplete backing order")
        return cls(tuple(i for i in order if i not in selected), selected)


@dataclass(frozen=True)
class Candidate:
    state_version: str
    vector: tuple
    training_eligible: bool = False


def project(frame, layout=None):
    """Project one decoded v2 frame with an independently supplied public layout.

    layout must be obtained from the current UI or uninterrupted public inputs.
    Structural checks below do not authenticate arbitrary user-supplied history.
    """
    if SCHEMA_SHA256 != V2_SHA or len(frame.state.vector) != 3118:
        raise ValueError("Expected pinned v2 base and supplements")
    data = frame.supplement.choice_metadata
    if not data or data["packet_sha256"] != frame.supplement.expectation.packet_sha256:
        raise ValueError("Missing current-frame control metadata")
    selection = data["selection"]
    if selection["task_name"] not in HAND_TASKS or not selection["multi_task"]:
        if layout is not None:
            raise ValueError("Unexpected HAND layout outside a multi-hand decision")
        return Candidate(STATE_VERSION, frame.state.vector)
    if not isinstance(layout, Layout):
        raise ValueError("HAND display order is unknown")
    choices = data["choices"]
    count = len(choices)
    if (count != len(layout.ranks())
            or tuple(selection["selected_original_slots_in_order"]) != layout.selected):
        raise ValueError("Frame and supplied selection order disagree")
    for i, row in enumerate(choices):
        if (row["kind_name"] != "CARD" or row["slot"] != i
                or row["source_ref"]["container"] != "bc.cards.hand"
                or row["source_ref"]["public_slot"] != i
                or frame.state.blocks["hand"][i]["selected"] != (i in layout.selected)):
            raise ValueError("HAND reference or selection flag disagrees")
    spec = next(b for b in schema()["extra_blocks"] if b["name"] == "choice_bindings")
    start = spec["offset"]
    old = frame.state.vector
    if (old[start] != schema()["availability"]["observed"]
            or tuple(old[start+1:start+1+count]) != tuple(range(1,count+1))
            or any(old[start+1+count:start+spec["size"]])):
        raise ValueError("Expected v2 observed references to current hand backing slots")
    vector = old[:start+1] + tuple(map(float,layout.ranks())) + old[start+1+count:]
    return Candidate(STATE_VERSION, vector)


def layout_from_candidate(candidate):
    """Use only the candidate state to decode the two publicly ordered lists."""
    if candidate.state_version != STATE_VERSION or len(candidate.vector) != 3118:
        raise ValueError("Expected versioned v3 HAND candidate")
    specs = schema()
    hand = next(b for b in specs["base_blocks"] if b["name"] == "hand")
    binds = next(b for b in specs["extra_blocks"] if b["name"] == "choice_bindings")
    counts = next(b for b in specs["extra_blocks"] if b["name"] == "counts")
    g = specs["base_blocks"][0]
    by_name = {f["name"]:i for i,f in enumerate(g["fields"])}
    v = candidate.vector
    # Env::observe writes raw CardSelectTask values into g[26]. A stale
    # task can remain after commit, so also require active input CARD_SELECT.
    player = next(b for b in specs["base_blocks"] if b["name"] == "player")
    inp = next(i for i,f in enumerate(player["fields"]) if f["name"] == "input_state")
    task_ids = {6, 9, 21, 22, 28}  # pinned include/combat/CardSelectInfo.h
    if (not v[by_name["in_battle"]] or v[player["offset"]+inp] != 2
            or v[by_name["selection_task"]] not in task_ids):
        raise ValueError("Not a HAND multi-select candidate")
    if v[counts["offset"]] != 2 or v[binds["offset"]] != 2:
        raise ValueError("Unknown HAND layout")
    n = v[counts["offset"]+1+counts["fields"].index("hand")]
    if int(n) != n or not 0 <= n <= 10:
        raise ValueError("Invalid hand count")
    n = int(n)
    segment = v[binds["offset"]+1:binds["offset"]+binds["size"]]
    if any(segment[n:]) or any(int(x) != x for x in segment[:n]):
        raise ValueError("Malformed HAND reference block")
    layout = Layout.from_ranks(tuple(int(x) for x in segment[:n]))
    for i in range(n):
        if bool(v[hand["offset"]+i*hand["width"]+5]) != (i in layout.selected):
            raise ValueError("HAND selected flag disagrees with signed rank")
    return layout
