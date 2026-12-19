"""Versioned, lossless decoder for the pinned 1761-value observation.

This module does not observe a game and cannot authenticate public knowledge.
Typed extras are a candidate transport contract, not an implemented producer.
Consequently even a structurally complete hand-written example is NOT eligible
for training. Unknown groups remain explicit and are never fabricated as zero.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import math
from numbers import Real
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping, Sequence

_PATH = Path(__file__).resolve().parents[2] / "contracts" / "state_schema.json"
# src/silent_env -> src -> project; keep imports independent of cwd.
_SCHEMA_BYTES = _PATH.read_bytes()
_SCHEMA = json.loads(_SCHEMA_BYTES)
SCHEMA_SHA256 = sha256(_SCHEMA_BYTES).hexdigest()
SCHEMA_VERSION = "silent-compact-state-v2-candidate"
EXTRA_SCHEMA_VERSION = "silent-compact-extras-v2-candidate"
UPSTREAM_COMMIT = "482b3ef29c93746ada7d6fd0fd16885d7cc30b1f"
# Local map-top-row-boss-edge-v1 overlay; the upstream commit itself is v3.
BASE_OBS_VERSION = 4
BASE_DIMENSION = 1761
EXTRA_DIMENSION = 1357
OBSERVATION_DIMENSION = BASE_DIMENSION + EXTRA_DIMENSION
_BLOCKS = {b["name"]: b for b in _SCHEMA["base_blocks"]}
_EXTRAS = {b["name"]: b for b in _SCHEMA["extra_blocks"]}
_LIMITS = _SCHEMA["capacity_limits"]
_DYNAMIC_FIELDS = ("combat_cost", "cost_for_turn", "special_data", "free_once")
_EVIDENCE_KINDS = {"visible", "public_history", "public_card_knowledge", "static_rule", "actual_counts"}
_MAX_EXACT_FLOAT32_INT = 2**24
_CARD_TYPES = _SCHEMA["native_card_types"]
if (set(_CARD_TYPES) != {str(v) for v in _SCHEMA["enums"]["CardId"].values()} or
        _CARD_TYPES.get("0") != "INVALID" or any(t not in {"ATTACK", "SKILL", "POWER", "CURSE", "STATUS", "INVALID"}
                                                 for t in _CARD_TYPES.values()) or
        any(t == "INVALID" for k, t in _CARD_TYPES.items() if k != "0")):
    raise RuntimeError("card type metadata does not cover the native ID domain")
if (_SCHEMA["schema"], _SCHEMA["extra_schema"], _SCHEMA["base_dimension"], _SCHEMA["extra_dimension"],
    _SCHEMA["candidate_dimension"], _SCHEMA["upstream_commit"], _SCHEMA["base_obs_version"]) != (
        SCHEMA_VERSION, EXTRA_SCHEMA_VERSION, BASE_DIMENSION, EXTRA_DIMENSION, OBSERVATION_DIMENSION, UPSTREAM_COMMIT, BASE_OBS_VERSION):
    raise RuntimeError("state schema and decoder version disagree")


class ObservationError(ValueError):
    """Wrong contract, malformed value, overflow or contradictory observation."""


def _integer(value: Any, label: str, minimum: int | None = None,
             maximum: int | None = None, *, typed: bool = False) -> int:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ObservationError(f"{label}: expected an integer, not bool/string/object")
    if typed and not isinstance(value, int):
        raise ObservationError(f"{label}: typed integer required")
    if not math.isfinite(float(value)) or int(value) != value:
        raise ObservationError(f"{label}: non-finite or fractional integer")
    result = int(value)
    if abs(result) > _MAX_EXACT_FLOAT32_INT:
        raise ObservationError(f"{label}: exceeds exact float32 integer range")
    if minimum is not None and result < minimum or maximum is not None and result > maximum:
        raise ObservationError(f"{label}: out of range [{minimum}, {maximum}]")
    return result


def _keys(value: Any, keys: Sequence[str] | set[str], label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or set(value) != set(keys):
        raise ObservationError(f"{label}: exact fields required: {sorted(keys)}")
    return value


def _freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(v) for v in value)
    return value


def schema() -> dict[str, Any]:
    """Return an independent schema copy, including all original character IDs."""
    return json.loads(_SCHEMA_BYTES)


def _cell(value: int, field: Mapping[str, Any], label: str) -> Any:
    kind = field["kind"]
    if kind == "bool":
        if value not in (0, 1):
            raise ObservationError(f"{label}: bool must be exactly 0 or 1")
        return bool(value)
    if kind in ("id_plus_one", "enum"):
        if kind == "id_plus_one" and value == 0:
            return None  # Explicit wire padding, never UNKNOWN.
        raw = value - 1 if kind == "id_plus_one" else value
        if raw not in _SCHEMA["enums"][field["domain"]].values():
            raise ObservationError(f"{label}: unknown {field['domain']} value {raw}")
        if field["domain"] == "CardId" and raw == 0:
            raise ObservationError(f"{label}: wire 1 is INVALID, not padding/card")
        return raw
    if kind == "counter_plus_one":
        if value < 0:
            raise ObservationError(f"{label}: counter+1 cannot be negative")
        return None if value == 0 else value - 1
    if "minimum" in field or "maximum" in field:
        _integer(value, label, field.get("minimum"), field.get("maximum"))
    return value


def _typed_base(values: tuple[float, ...]) -> dict[str, tuple[dict[str, Any], ...]]:
    result = {}
    for name, block in _BLOCKS.items():
        rows = []
        for row in range(block["rows"]):
            start = block["offset"] + row * block["width"]
            rows.append({f["name"]: _cell(int(values[start + j]), f, f"{name}[{row}].{f['name']}")
                         for j, f in enumerate(block["fields"])})
        result[name] = tuple(rows)
    # Choice arguments are a tagged union, not universal card IDs.
    kinds = _SCHEMA["enums"]["ChoiceKind"]
    for i, row in enumerate(result["choices"]):
        kind = row["kind"]
        domain = {kinds["CARD"]: "CardId", kinds["RELIC"]: "RelicId", kinds["POTION"]: "Potion",
                  kinds["MATCH_CARD"]: "CardId"}.get(kind)
        if domain:
            row["arg0"] = _cell(row["arg0"], {"kind": "id_plus_one", "domain": domain}, f"choices[{i}].arg0")
        if kind == kinds["CARD"] and row["arg1"] not in (0, 1):
            raise ObservationError("card choice upgrade flag must be 0/1")
        if kind == kinds["NONE"] and any(values[_BLOCKS["choices"]["offset"] + 6*i + j] for j in range(1, 6)):
            raise ObservationError("non-empty NONE choice")
    return result


def _base_integrity(blocks: Mapping[str, Any]) -> None:
    g, p, cl = blocks["global"][0], blocks["player"][0], blocks["class"][0]
    for name, value in (("relics", g["relic_count"]), ("deck", g["deck_count"]), ("potions", g["potion_capacity"]),
                        ("hand", p["hand_count"]), ("draw", p["draw_count"]), ("orbs", cl["orb_slots"])):
        _integer(value, name + " count", 0, _LIMITS[name])
    _integer(g["ascension"], "ascension", 0, 20)
    for node in blocks["map"][14*7:15*7]:
        if node["edges"] not in (0, 2):
            raise ObservationError("local v4 top-row boss edge must be absent or sentinel bit1 (2)")
    for name in ("deck", "relics", "hand", "draw", "discard", "exhaust"):
        empty = False
        for row in blocks[name]:
            if row["id"] is None:
                empty = True
                if any(v not in (None, 0, False) for k, v in row.items() if k != "id"):
                    raise ObservationError(f"{name}: nonzero padding")
            elif empty or row["id"] == _SCHEMA["enums"]["RelicId" if name == "relics" else "CardId"].get("INVALID"):
                raise ObservationError(f"{name}: hole or invalid occupied ID")
    for name, count in (("deck", g["deck_count"]), ("relics", g["relic_count"]),
                        ("hand", p["hand_count"]), ("draw", p["draw_count"])):
        if sum(row["id"] is not None for row in blocks[name]) != count:
            raise ObservationError(f"{name}: count disagrees with slots")
    cards = [(r["id"], int(r["upgraded"])) for r in blocks["draw"] if r["id"] is not None]
    if cards != sorted(cards):
        raise ObservationError("draw pile must be an unordered canonical multiset")
    if not g["in_battle"]:
        for name in ("player", "monsters", "hand", "draw", "discard", "exhaust"):
            for row in blocks[name]:
                if any(v not in (None, 0, False) for v in row.values()):
                    raise ObservationError(f"{name}: stale combat values outside combat")
    elif (p["hp"], p["max_hp"]) != (g["hp"], g["max_hp"]):
        raise ObservationError("global/player HP disagreement")


def _dynamics(value: Any, label: str) -> tuple[int, int, int, bool]:
    v = _keys(value, _DYNAMIC_FIELDS, label)
    if type(v["free_once"]) is not bool:
        raise ObservationError(label + ".free_once: strict bool required")
    return (_integer(v["combat_cost"], label + ".combat_cost", -128, 127, typed=True),
            _integer(v["cost_for_turn"], label + ".cost_for_turn", -128, 127, typed=True),
            _integer(v["special_data"], label + ".special_data", -32768, 32767, typed=True), v["free_once"])


def canonical_public_inventory(cards: Sequence[Mapping[str, Any]]) -> tuple[Mapping[str, Any], ...]:
    """Sort already-public cards. Reject hidden IDs/metadata rather than consume them.

    This helper does not establish that the supplied dynamics are public. Its
    input must come from a separately verified visibility/history producer.
    """
    validated = []
    for i, row in enumerate(cards):
        _keys(row, {"id", "upgraded", *_DYNAMIC_FIELDS}, f"public_inventory[{i}]")
        raw_id = _integer(row["id"], "card ID", 1, max(_SCHEMA["enums"]["CardId"].values()), typed=True)
        if type(row["upgraded"]) is not bool:
            raise ObservationError("upgraded must be bool")
        dyn = _dynamics({k: row[k] for k in _DYNAMIC_FIELDS}, f"public_inventory[{i}]")
        validated.append((raw_id, row["upgraded"], *dyn))
    validated.sort()
    fields = ("id", "upgraded", *_DYNAMIC_FIELDS)
    return tuple(_freeze(dict(zip(fields, row))) for row in validated)


@dataclass(frozen=True)
class DecodedObservation:
    base: tuple[float, ...]
    blocks: Mapping[str, Any]
    extra_vector: tuple[float, ...]
    extra_groups: Mapping[str, Any]
    blockers: tuple[str, ...]
    schema_sha256: str = SCHEMA_SHA256
    schema_version: str = SCHEMA_VERSION

    @property
    def vector(self) -> tuple[float, ...]:
        return self.base + self.extra_vector

    @property
    def structurally_complete(self) -> bool:
        return not self.blockers

    @property
    def training_eligible(self) -> bool:
        # A client-supplied "observed" marker is not native equivalence proof.
        return False

    @property
    def training_blockers(self) -> tuple[str, ...]:
        return self.blockers + ("complete_public_supplement_not_certified", "independent_state_validation_not_accepted")


def _row_list(value: Any, expected: int, label: str) -> list[Any]:
    if not isinstance(value, (list, tuple)) or len(value) != expected:
        raise ObservationError(f"{label}: expected {expected} rows, no truncation")
    return list(value)


def _group_value(name: str, value: Any, blocks: Mapping[str, Any], counts: Mapping[str, int] | None,
                 groups: Mapping[str, Any]) -> list[float]:
    g, p, cl = blocks["global"][0], blocks["player"][0], blocks["class"][0]
    spec = _EXTRAS[name]
    if name == "counts":
        _keys(value, _LIMITS, name)
        vals = {k: _integer(value[k], "counts." + k, 0, cap, typed=True) for k, cap in _LIMITS.items()}
        fixed = dict(relics=g["relic_count"], deck=g["deck_count"], hand=p["hand_count"], draw=p["draw_count"],
                     discard=sum(r["id"] is not None for r in blocks["discard"]),
                     exhaust=sum(r["id"] is not None for r in blocks["exhaust"]),
                     monsters=sum(r["id"] is not None for r in blocks["monsters"]),
                     potions=g["potion_capacity"], orbs=cl["orb_slots"],
                     nightmares=sum(cl[f"nightmare_{i}_id"] is not None for i in range(4)))
        for k, v in fixed.items():
            if vals[k] != v:
                raise ObservationError("counts disagree: " + k)
        if sum(r["kind"] != 0 for r in blocks["choices"]) > vals["choices"]:
            raise ObservationError("choices exceed actual count")
        return list(vals.values())
    if counts is None:
        raise ObservationError(f"{name}: observed group requires observed actual counts")
    if name.endswith("_dynamics"):
        pile = name.removesuffix("_dynamics")
        rows = _row_list(value, counts["nightmares" if pile == "nightmare" else pile], name)
        values = [_dynamics(row, f"{name}[{i}]") for i, row in enumerate(rows)]
        if pile == "hand":
            for i, row in enumerate(values):
                if row[1] != blocks["hand"][i]["cost_for_turn"]:
                    raise ObservationError("hand dynamic cost disagrees with base")
        if pile == "draw":
            keys = [(blocks["draw"][i]["id"], blocks["draw"][i]["upgraded"], *d) for i, d in enumerate(values)]
            if keys != sorted(keys):
                raise ObservationError("draw dynamics must sort full public semantics; no hidden tie order")
        return [int(x) for row in values for x in row]
    if name == "deck_misc":
        return [_integer(x, name, -32768, 32767, typed=True) for x in _row_list(value, counts["deck"], name)]
    if name == "choice_bindings":
        rows = _row_list(value, counts["choices"], name)
        result = []
        ranges = ((1, 10, "hand"), (11, 74, "draw"), (75, 138, "discard"), (139, 202, "exhaust"), (203, 298, "deck"))
        for i, v in enumerate(rows):
            ref = _integer(v, name, 0, 298, typed=True)
            if ref:
                pile, index = next((n, ref-start) for start, end, n in ranges if start <= ref <= end)
                choice = blocks["choices"][i]
                if index >= counts[pile] or choice["kind"] != _SCHEMA["enums"]["ChoiceKind"]["CARD"]:
                    raise ObservationError("choice references absent public card")
                card = blocks[pile][index]
                if (choice["arg0"], bool(choice["arg1"])) != (card["id"], card["upgraded"]):
                    raise ObservationError("choice binding identity mismatch")
            result.append(ref)
        return result
    if name == "turn_counters":
        _keys(value, spec["fields"], name)
        result = [_integer(value[k], name+"."+k, 0, 32767, typed=True) for k in spec["fields"]]
        if result[1] + result[2] > result[0]:
            raise ObservationError("attacks+skills exceeds cards played")
        return result
    if name == "relic_flags":
        _keys(value, spec["fields"], name)
        ids = {r["id"] for r in blocks["relics"]}
        names = ("LIZARD_TAIL", "MAW_BANK", "NECRONOMICON", "HOVERING_KITE")
        result = []
        for field, relic in zip(spec["fields"], names):
            val = value[field]
            if type(val) is not bool:
                raise ObservationError("relic flag requires strict bool")
            if val and _SCHEMA["enums"]["RelicId"][relic] not in ids:
                raise ObservationError("flag set for absent relic")
            if val and field in spec["fields"][2:] and not g["in_battle"]:
                raise ObservationError("turn relic flag outside combat")
            result.append(int(val))
        return result
    if name == "bottled_refs":
        _keys(value, spec["fields"], name)
        relic_ids = {r["id"] for r in blocks["relics"] if r["id"] is not None}
        result = []
        for field, relic, card_type in zip(spec["fields"],
                ("BOTTLED_FLAME", "BOTTLED_LIGHTNING", "BOTTLED_TORNADO"), ("ATTACK", "SKILL", "POWER")):
            ref = _integer(value[field], name + "." + field, 0, counts["deck"], typed=True)
            if ref:
                if _SCHEMA["enums"]["RelicId"][relic] not in relic_ids:
                    raise ObservationError("bottled reference without corresponding relic")
                card = blocks["deck"][ref-1]
                if card["id"] is None or _CARD_TYPES[str(card["id"])] != card_type:
                    raise ObservationError("bottled reference has incompatible permanent-deck card type")
            result.append(ref)
        return result
    if name == "known_positions":
        rows = _row_list(value, counts["known_positions"], name)
        seen_refs, seen_positions, sort_keys, result = set(), set(), [], []
        for row in rows:
            _keys(row, spec["fields"], name)
            ref = _integer(row["public_draw_index_plus_one"], name, 1, counts["draw"], typed=True)
            top = _integer(row["from_top"], name, -1, counts["draw"]-1, typed=True)
            bottom = _integer(row["from_bottom"], name, -1, counts["draw"]-1, typed=True)
            if top == bottom == -1 or top >= 0 and bottom >= 0 and top+bottom != counts["draw"]-1:
                raise ObservationError("inconsistent known pile position")
            position = top if top >= 0 else counts["draw"]-1-bottom
            if ref in seen_refs or position in seen_positions:
                raise ObservationError("duplicate public instance or known position")
            seen_refs.add(ref); seen_positions.add(position); sort_keys.append(position)
            result += [ref, top, bottom]
        if sort_keys != sorted(sort_keys):
            raise ObservationError("known positions must follow increasing from-top position")
        return result
    if name == "event_values":
        _keys(value, ("phase", "options"), name)
        result = [_integer(value["phase"], "event phase", 0, typed=True)]
        options = _row_list(value["options"], 16, "event options")
        for row in options:
            _keys(row, _SCHEMA["event_number_fields"], "event numbers")
            bits, values = 0, []
            for i, key in enumerate(_SCHEMA["event_number_fields"]):
                val = row[key]
                if val is None:
                    values.append(0)
                    continue
                bits |= 1 << i
                if key.endswith("_percent"):
                    if isinstance(val, bool) or not isinstance(val, Real) or not math.isfinite(val) or not 0 <= val <= 100:
                        raise ObservationError("probability must be finite percent in [0,100]")
                    values.append(float(val))
                else:
                    values.append(_integer(val, "event."+key, None if key == "max_hp_delta" else 0, typed=True))
            result += [bits, *values]
        return result
    raise ObservationError("unimplemented extra group")


def decode_observation(base1761: Sequence[Real], *, obs_version: int, upstream_commit: str,
                       extras: Mapping[str, Any] | None = None) -> DecodedObservation:
    """Decode exactly one snapshot. Versions must come from the caller's binding.

    extras={schema, base_sha256, groups}. base_sha256 is computed by
    base_observation_digest rejects different base values. Identical base vectors
    can occur at different frames; this digest is not a trusted freshness token.
    Each group is observed/value/evidence, unknown/reason, or not_applicable.
    These markers are untrusted claims; training remains disabled.
    """
    if type(obs_version) is not int or obs_version != BASE_OBS_VERSION or upstream_commit != UPSTREAM_COMMIT:
        raise ObservationError("unsupported upstream commit or observation version")
    try:
        width = len(base1761)
    except TypeError as exc:
        raise ObservationError("base observation must be a numeric sequence") from exc
    if width != BASE_DIMENSION:
        raise ObservationError("base observation must contain exactly 1761 values")
    base = tuple(float(_integer(v, f"base[{i}]")) for i, v in enumerate(base1761))
    blocks = _typed_base(base)
    _base_integrity(blocks)
    groups, blockers, output = {}, [], []
    incoming = {}
    if extras is not None:
        _keys(extras, ("schema", "base_sha256", "groups"), "extras")
        if extras["schema"] != EXTRA_SCHEMA_VERSION or extras["base_sha256"] != base_observation_digest(base):
            raise ObservationError("wrong extras version or base snapshot binding")
        incoming = extras["groups"]
        if not isinstance(incoming, Mapping) or set(incoming) - set(_EXTRAS):
            raise ObservationError("unknown extra group (hidden/unreviewed fields forbidden)")
    counts = None
    for name, spec in _EXTRAS.items():
        group = incoming.get(name, {"availability": "unknown", "reason": "missing"})
        if not isinstance(group, Mapping):
            raise ObservationError(name + ": group must be a mapping")
        availability = group.get("availability")
        if not isinstance(availability, str) or availability not in _SCHEMA["availability"]:
            raise ObservationError(name + ": invalid availability")
        values = []
        active = spec["scope"] == "always" or spec["scope"] == "combat" and blocks["global"][0]["in_battle"] or spec["scope"] == "event" and not blocks["global"][0]["in_battle"] and blocks["global"][0]["screen"] == _SCHEMA["enums"]["ScreenState"]["EVENT_SCREEN"]
        if availability == "unknown":
            _keys(group, ("availability", "reason"), name)
            if not isinstance(group["reason"], str) or not group["reason"].strip():
                raise ObservationError(name + ": unknown needs an explicit reason")
            blockers.append(name + ":unknown:" + group["reason"])
        elif availability == "not_applicable":
            _keys(group, ("availability",), name)
            if active:
                raise ObservationError(name + ": applicable group cannot be marked inapplicable")
        else:
            _keys(group, ("availability", "value", "evidence"), name)
            evidence = _keys(group["evidence"], ("kind", "reference"), name + ".evidence")
            if evidence["kind"] not in _EVIDENCE_KINDS or not isinstance(evidence["reference"], str) or not evidence["reference"].strip():
                raise ObservationError(name + ": public source claim required")
            if name == "known_positions" and evidence["kind"] not in {"visible", "public_history"}:
                raise ObservationError("known order requires visible/public-history evidence")
            if name == "bottled_refs" and isinstance(group["value"], Mapping) and any(group["value"].values()) and evidence["kind"] not in {"visible", "public_history"}:
                raise ObservationError("bottled binding requires visible/public-history evidence")
            if not active:
                raise ObservationError(name + ": observed group outside applicable context")
            values = _group_value(name, group["value"], blocks, counts, groups)
            if name == "counts":
                counts = group["value"]
        if len(values) > spec["size"]-1:
            raise ObservationError(name + ": overflow")
        output += [_SCHEMA["availability"][availability], *values, *([0] * (spec["size"]-1-len(values)))]
        groups[name] = group
    if blocks["class"][0]["character"] != _SCHEMA["enums"]["CharacterClass"]["SILENT"]:
        blockers.append("training_scope_requires_silent_but_fields_preserved")
    assert len(output) == EXTRA_DIMENSION
    return DecodedObservation(base, _freeze(blocks), tuple(float(x) for x in output), _freeze(groups), tuple(blockers))


def base_observation_digest(values: Sequence[Real]) -> str:
    """Exact numeric binding for an integral base vector, independent of JSON float spelling."""
    if len(values) != BASE_DIMENSION:
        raise ObservationError("digest requires 1761 values")
    ints = [_integer(v, f"digest[{i}]") for i, v in enumerate(values)]
    return sha256(json.dumps(ints, separators=(",", ":")).encode("ascii")).hexdigest()
