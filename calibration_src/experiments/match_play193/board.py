"""The public 3-by-4 Match and Keep board and the compact positions in CM's choose list."""
from dataclasses import dataclass

from silent_env.action193 import choice_action
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema

EVENT = schema()["enums"]["Event"]["MATCH_AND_KEEP"] + 1
MAX_CARD_WIRE = max(schema()["enums"]["CardId"].values()) + 1
BOARD_START = 322
BOARD_SIZE = 12
ATTEMPTS_CELL = BOARD_START + 4


@dataclass(frozen=True)
class Board:
    card_ids: tuple
    selectable: tuple
    first: int | None
    attempts: int

    def bindings(self):
        return {choice_action(slot): 81 + cell for slot, cell in enumerate(self.selectable)}


def read_board(packet, attempts):
    """Read only the kernel's published observation. Physical cells stay fixed as choices move."""
    v = packet.state.vector
    rows = packet.choice_metadata.get("choices", ())
    signed = packet.packet_sha256
    if (not signed or signed != packet.choice_metadata.get("packet_sha256")
            or len(v) != 3118 or v[6:10] != (1, 0, 3, EVENT)
            or type(attempts) is not int or not 1 <= attempts <= 5 or len(rows) != BOARD_SIZE):
        raise InterfaceMismatch("Expected a current public Match and Keep board and its remaining attempts")
    ids, selectable, face_up = [], [], []
    for cell, row in enumerate(rows):
        start = BOARD_START + 6 * cell
        kind, card, active, first, unused, enabled = v[start:start+6]
        source = row["source_ref"]
        if (kind != 13 or not 0 <= card <= MAX_CARD_WIRE or int(card) != card or unused != 0
                or any(x not in (0, 1) for x in (active, first, enabled))
                or bool(enabled) != (bool(active) and not first) or (first and not active)
                or (not card and (first or not active))
                or (row["slot"], row["sim_action"], row["kind_name"], row["described"]) != (cell, 81+cell, "MATCH_CARD", True)
                or (source["public_slot"], source["base_offset"], source["container"]) != (cell, start, "Env.matchSeen.public_grid")
                or row["parameters"] != (card, active, first, unused)
                or enabled != row["legal"] or enabled != packet.backend_mask[81+cell]):
            raise InterfaceMismatch("Match and Keep choice metadata disagrees with its public cell")
        if first:
            face_up.append(cell)
        if enabled:
            selectable.append(cell)
        ids.append(int(card))
    if len(face_up) > 1 or v[29] != (face_up[0] if face_up else -1):
        raise InterfaceMismatch("Ambiguous first flip")
    return Board(tuple(ids), tuple(selectable), next(iter(face_up), None), attempts)


def policy_vector(packet, attempts):
    read_board(packet, attempts)
    v = packet.state.vector
    return (*v[:ATTEMPTS_CELL], attempts, *v[ATTEMPTS_CELL+1:])
