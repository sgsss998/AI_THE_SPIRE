"""One reviewed card-cost encoding difference; never an action legality rule.

Comparison uses native numeric convention. Only the 13 listed curse IDs have
backend -3 <-> native -2 translation. X-cost -1, other negative values, positive
costs and every other card retain their wire values. S remains backend-native.

Evidence: Cards.h:getEnergyCost, lines 950-971, separates status/skill -2 from
these curse -3 entries. CardInstance.cpp:11-13 copies that cost into costForTurn.
Each corresponding original-game curse constructor calls AbstractCard.<init>
with BIPUSH -2 at bytecode offset 11 (read-only inspection, 2026-11-18).
CardInstance.cpp:320-331 separately checks Blue Candle / Medical Kit: negative
cost cannot decide the legal action mask.
"""
from dataclasses import dataclass, asdict

MAPPING_VERSION = "native-backend-card-cost-v1"
CURSE_SENTINEL_RULE = "reviewed-curse-backend-minus3-native-minus2"
CURSE_MINUS_THREE_IDS = frozenset({
    "AscendersBane", "Clumsy", "CurseOfTheBell", "Decay", "Doubt", "Injury",
    "Necronomicurse", "Normality", "Pain", "Parasite", "Regret", "Shame", "Writhe",
})
# Evidence pins identify the reviewed sources; this module does not alter them.
EVIDENCE_SHA256 = {
    "Cards.h": "5e8f919d88cee3272e5785f0f344496b8432f9e928ef0262a2e8e5ebde8e3923",
    "CardInstance.cpp": "247eb1498e1ab9e5f9c6d9178d4470614185628422a8cfb5889d3c891e68719a",
    "original_desktop_jar": "dd60a613a6178e08f1a57bcb8d5747e33c21fd49e743b88d76e9d74042803b2a",
}


def _validate(native_id, wire_cost):
    if type(native_id) is not str or not native_id:
        raise ValueError("Cost mapping needs a canonical native card ID string")
    if type(wire_cost) is not int:
        raise ValueError("Cost mapping requires an exact integer, not a coerced value")


def backend_to_native_cost(native_id: str, wire_cost: int) -> int:
    """Translate only the proven backend sentinel into native comparison space."""
    _validate(native_id, wire_cost)
    return -2 if native_id in CURSE_MINUS_THREE_IDS and wire_cost == -3 else wire_cost


def native_to_backend_cost(native_id: str, wire_cost: int) -> int:
    """Future Native->S boundary: translate only the reviewed card-specific sentinel.

    This is the inverse of the reviewed -3/-2 pair, not a claimed bijection over
    arbitrary modified card costs. No S vector or engine state is changed here.
    """
    _validate(native_id, wire_cost)
    return -3 if native_id in CURSE_MINUS_THREE_IDS and wire_cost == -2 else wire_cost


@dataclass(frozen=True)
class CostComparison:
    native_id: str
    wire_value: int
    wire_dialect: str
    comparison_value: int
    mapping_version: str
    rule: str
    mapping_applied: bool

    def evidence(self):
        return asdict(self)


def comparison_cost(native_id: str, wire_cost: int, *, dialect: str) -> CostComparison:
    _validate(native_id, wire_cost)
    if dialect not in ("native", "backend"):
        raise ValueError("Unrecognized cost dialect")
    value = backend_to_native_cost(native_id, wire_cost) if dialect == "backend" else wire_cost
    known_pair = native_id in CURSE_MINUS_THREE_IDS and (
        (dialect == "backend" and wire_cost == -3) or (dialect == "native" and wire_cost == -2))
    return CostComparison(native_id, wire_cost, dialect, value, MAPPING_VERSION,
                          CURSE_SENTINEL_RULE if known_pair else "identity-no-proven-translation",
                          value != wire_cost)
