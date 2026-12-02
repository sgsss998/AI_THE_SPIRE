"""Field-level native capture / simulator replay comparison, never a game driver.

Missing is not zero. Backend-only move/RNG/draw order never substitute for public
fields. Exact capture binding is distinct from simulation provenance and effects.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import struct

from .registry import CardRegistry, RegistryError
from .cost_semantics import comparison_cost

SCHEMA = "native-sim-fields-v1"
CAPTURE_SCHEMA = "native-capture-alignment-v1"
MISSING = object()
STATUSES = ("equal", "mismatch", "unknown", "unsupported")
# Explicit reviewed ID translations; other enum names remain unsupported.
POWER_IDS = {"STRENGTH": "Strength", "DEXTERITY": "Dexterity", "FOCUS": "Focus",
    "WEAK": "Weakened", "VULNERABLE": "Vulnerable", "FRAIL": "Frail",
    "POISON": "Poison", "ARTIFACT": "Artifact", "RITUAL": "Ritual",
    "THORNS": "Thorns", "PLATED_ARMOR": "Plated Armor", "ACCURACY": "Accuracy",
    "AFTER_IMAGE": "After Image", "BLUR": "Blur", "NOXIOUS_FUMES": "Noxious Fumes",
    "WRAITH_FORM": "Wraith Form v2", "THOUSAND_CUTS": "Thousand Cuts"}
MONSTER_IDS = {"CULTIST": "Cultist", "JAW_WORM": "JawWorm", "LOOTER": "Looter",
    "MUGGER": "Mugger", "GREEN_LOUSE": "FuzzyLouseDefensive", "RED_LOUSE": "FuzzyLouseNormal",
    "ACID_SLIME_L": "AcidSlime_L", "ACID_SLIME_M": "AcidSlime_M", "ACID_SLIME_S": "AcidSlime_S",
    "SPIKE_SLIME_L": "SpikeSlime_L", "SPIKE_SLIME_M": "SpikeSlime_M", "SPIKE_SLIME_S": "SpikeSlime_S",
    "FUNGI_BEAST": "FungiBeast", "SENTRY": "Sentry", "GREMLIN_NOB": "GremlinNob",
    "LAGAVULIN": "Lagavulin", "SLIME_BOSS": "SlimeBoss", "HEXAGHOST": "Hexaghost",
    "THE_GUARDIAN": "TheGuardian", "SHELLED_PARASITE": "Shelled Parasite"}


class CaptureError(ValueError):
    pass


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def json_hash(value):
    return hashlib.sha256(_json(value).encode()).hexdigest()


def capture_digest(value):
    """NativeCaptureValues.java native-typed-v1, including bool/int distinction."""
    def encode(v):
        if v is None:
            return b"n;"
        if type(v) is bool:
            return b"b1;" if v else b"b0;"
        if type(v) is int and -(2**63) <= v < 2**63:
            return b"i" + str(v).encode() + b";"
        if type(v) is float and math.isfinite(v):
            return b"d" + struct.pack(">d", v).hex().encode() + b";"
        if type(v) is str:
            raw = v.encode()
            return b"s" + str(len(raw)).encode() + b":" + raw
        if type(v) is list:
            return b"l" + str(len(v)).encode() + b":" + b"".join(encode(x) for x in v) + b";"
        if type(v) is dict and all(type(k) is str for k in v):
            return (b"m" + str(len(v)).encode() + b":" + b"".join(
                encode(k) + encode(v[k]) for k in sorted(v, key=lambda k: k.encode())) + b";")
        raise CaptureError("Invalid native-typed-v1 value")
    return hashlib.sha256(encode(value)).hexdigest()


def _require(condition, reason):
    if not condition:
        raise CaptureError(reason)


def _strict_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise CaptureError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    raw = Path(path).read_bytes()
    value = json.loads(raw, object_pairs_hook=_strict_pairs,
                       parse_constant=lambda x: (_ for _ in ()).throw(CaptureError("Nonfinite JSON")))
    return value, {"path": str(Path(path).resolve()), "sha256": hashlib.sha256(raw).hexdigest()}


def _jsonl(path):
    raw = Path(path).read_bytes()
    rows = []
    for number, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line, object_pairs_hook=_strict_pairs)
        _require(type(row) is dict, "JSONL row is not an object")
        rows.append((number, row))
    return rows, {"path": str(Path(path).resolve()), "sha256": hashlib.sha256(raw).hexdigest(),
                  "bytes": len(raw)}


@dataclass(frozen=True)
class Capture:
    payload: dict
    evidence: dict


def verify_capture_record(row, *, bridge_row=None, scope=None):
    """Verify the bracket itself; exact bridge binding additionally requires a source window."""
    _require(row.get("kind") == "native_capture", "Not a native_capture record")
    d = row.get("data")
    _require(type(d) is dict and d.get("schema") == CAPTURE_SCHEMA, "Wrong capture schema")
    session, seq, counter = row.get("session"), row.get("seq"), d.get("capture_sequence")
    _require(type(session) is str and session and type(seq) is int and seq > 0
             and type(counter) is int and counter > 0, "Invalid native sequence/session")
    _require(d.get("capture_id") == f"{session}:capture:{counter}", "Capture ID/session mismatch")
    _require(d.get("capture_status") == "recorded_equal" and d.get("hash_encoding") == "native-typed-v1",
             "Capture is not recorded_equal native-typed-v1")
    _require(type(d.get("thread_id")) is int and d["thread_id"] > 0
             and type(d.get("expected_game_thread_id")) is int
             and d["thread_id"] == d["expected_game_thread_id"]
             and type(d.get("depth")) is int and d["depth"] == 0
             and d.get("nested_seen") is False, "Wrong capture thread or reentry")
    pre, post = d.get("pre"), d.get("post")
    _require(type(pre) is dict and type(post) is dict, "Missing pre/post snapshot")
    before, after = capture_digest(pre), capture_digest(post)
    _require(before == d.get("pre_native_sha256") and after == d.get("post_native_sha256"), "Capture hash mismatch")
    _require(before == after and d.get("observed_bracket_equal") is True, "Native bracket changed")
    _require("memory_before" in d and "memory_after" in d and d.get("memory_bracket_equal") is True
             and capture_digest(d["memory_before"]) == capture_digest(d["memory_after"]), "Memory bracket changed/missing")
    evidence = {"native_session": session, "native_sequence": seq, "capture_id": d["capture_id"],
        "capture_sequence": counter, "pre_native_sha256": before, "post_native_sha256": after,
        "bracket_verified": True, "exact_capture_binding": False,
        "binding_limit": "No independently bounded bridge observation supplied"}
    if bridge_row is not None:
        _require(type(scope) is dict, "Explicit source scope required with bridge row")
        for key in ("native_after_sequence", "native_through_sequence", "bridge_sequence"):
            _require(type(scope.get(key)) is int, f"Invalid scope {key}")
        _require(0 <= scope["native_after_sequence"] < seq <= scope["native_through_sequence"], "Capture outside source window")
        _require(scope.get("native_session") == session and scope.get("bridge_session") == bridge_row.get("session")
                 and type(bridge_row.get("sequence")) is int
                 and scope["bridge_sequence"] == bridge_row["sequence"] > 0, "Cross-session/frame bridge binding")
        raw = bridge_row.get("raw")
        _require(type(raw) is dict and bridge_row.get("raw_hash") == json_hash(raw), "Bridge raw hash mismatch")
        metadata = raw.get("capture_alignment")
        _require(type(metadata) is dict and metadata.get("schema") == CAPTURE_SCHEMA
                 and metadata.get("native_session") == session and metadata.get("capture_id") == d["capture_id"]
                 and type(metadata.get("capture_sequence")) is int and metadata["capture_sequence"] == counter
                 and type(metadata.get("native_record_sequence")) is int and metadata["native_record_sequence"] == seq
                 and metadata.get("status") == "recorded_equal", "Bridge capture metadata mismatch")
        _require(raw.get("ready_for_command") is True and not raw.get("error"), "Bridge frame is not ready")
        evidence.update(exact_capture_binding=True, binding_limit=None, source_scope=scope,
                        bridge_session=bridge_row["session"], bridge_sequence=bridge_row["sequence"],
                        bridge_raw_sha256=bridge_row["raw_hash"])
    return Capture(post, evidence)


def load_native_capture(native_log, capture_id, *, bridge_log=None, scope=None):
    rows, source = _jsonl(native_log)
    matches = [(line, row) for line, row in rows if row.get("kind") == "native_capture"
               and type(row.get("data")) is dict and row["data"].get("capture_id") == capture_id]
    _require(len(matches) == 1, "Capture ID must identify one native record")
    line, row = matches[0]
    bridge = None
    bridge_source = None
    if bridge_log is not None:
        bridges, bridge_source = _jsonl(bridge_log)
        found = [(ln, r) for ln, r in bridges
                 if _get(_get(_get(r, "raw"), "capture_alignment"), "capture_id") == capture_id]
        _require(len(found) == 1, "Capture ID is missing/reused in bridge archive")
        bridge_line, bridge = found[0]
        bridge_source["line"] = bridge_line
    capture = verify_capture_record(row, bridge_row=bridge, scope=scope)
    source["line"] = line
    return Capture(capture.payload, {**capture.evidence, "native_source": source,
                                    "bridge_source": bridge_source})


def _get(obj, key):
    return obj.get(key, MISSING) if type(obj) is dict else MISSING


def _cell(value=MISSING, *, kind=None, source="", unsupported=None):
    if unsupported:
        return {"presence": "unsupported", "reason": unsupported, "source": source}
    if value is MISSING or value is None:
        return {"presence": "missing" if value is MISSING else "null", "source": source}
    if kind is not None and type(value) is not kind:
        return {"presence": "invalid", "reason": f"Expected {kind.__name__}", "source": source}
    return {"presence": "value", "value": value, "source": source}


def _put(fields, key, node, name, kind=None, *, source="", unsupported=None):
    fields[key] = _cell(_get(node, name), kind=kind, source=source or name, unsupported=unsupported)


def _card_id(value, registry, source):
    cell = _cell(value, kind=str, source=source)
    if cell["presence"] != "value":
        return cell
    try:
        entry = registry.resolve(value)
        if entry.native_id != value:
            raise RegistryError("Alias is not canonical native ID")
    except RegistryError:
        return _cell(source=source, unsupported=f"Unmapped/noncanonical card ID: {value}")
    return cell


def _cards(fields, key, rows, registry, *, native, deck=False):
    fields[key + ".count"] = _cell(len(rows) if type(rows) is list else MISSING, kind=int)
    if type(rows) is not list:
        return
    mapping = {"upgrades": "times_upgraded" if native else "upgrades",
               "base_cost": "cost", "current_cost": "cost_for_turn", "misc": "misc",
               "exhaust": "exhaust", "retain": "retain", "self_retain": "self_retain"}
    for i, card in enumerate(rows):
        prefix = f"{key}[{i}]"
        cid = _get(card, "id")
        fields[prefix + ".id"] = _card_id(cid, registry, prefix + ".id")
        for dest, source in mapping.items():
            reason = None
            if not native and source in ("misc", "exhaust", "retain", "self_retain") and not (deck and source == "misc"):
                reason = "Replay cardInst does not export this field; special is not generic misc"
            if not native and deck and source in ("cost", "cost_for_turn", "exhaust", "retain", "self_retain"):
                reason = "Replay master-deck card does not export this field"
            if not native and cid == "Searing Blow" and dest == "upgrades":
                reason = "Replay upgrades collapses Searing Blow count to bool"
            _put(fields, prefix + "." + dest, card, source,
                 bool if dest in ("exhaust", "retain", "self_retain") else int,
                 source=prefix + "." + source, unsupported=reason)
            if dest in ("base_cost", "current_cost"):
                cell = fields[prefix + "." + dest]
                if cell["presence"] == "value" and type(cid) is str and cid:
                    normalized = comparison_cost(cid, cell["value"], dialect="native" if native else "backend")
                    cell["cost_mapping"] = normalized.evidence()
                    cell["value"] = normalized.comparison_value
        public_cost = _get(card, "public_cost")
        cost_schema = type(public_cost) is dict and public_cost.get("schema") == "public-card-cost-v1"
        reason = None if native or cost_schema else "Replay lacks publicly inspectable cost token"
        _put(fields, prefix + ".public_cost.available", public_cost, "available", bool, unsupported=reason)
        available = _get(public_cost, "available")
        fields[prefix + ".public_cost.text"] = _cell(
            _get(public_cost, "text") if available is True and cost_schema else MISSING,
            kind=str, unsupported=reason)


def _powers(fields, key, rows, *, native):
    if type(rows) is not list:
        fields[key + ".ids"] = _cell()
        return
    powers = {}
    for row in rows:
        if native:
            name, amount = _get(row, "id"), _get(row, "amount")
        elif type(row) is list and len(row) == 2 and type(row[0]) is str and row[0] in POWER_IDS:
            name, amount = POWER_IDS[row[0]], row[1]
        else:
            fields[key + ".ids"] = _cell(unsupported="Unmapped/malformed replay power enum")
            return
        if type(name) is not str or name in powers:
            fields[key + ".ids"] = _cell(unsupported="Missing/duplicate native power identity")
            return
        powers[name] = amount
        fields[key + f"[{name}].amount"] = _cell(amount, kind=int)
        fields[key + f"[{name}].type"] = (_cell(_get(row, "type"), kind=str) if native else
            _cell(unsupported="Replay power does not export native type/duration semantics"))
    fields[key + ".ids"] = _cell(sorted(powers))


def _intent(fields, key, node, *, native):
    source = node if native else _get(node, "public_intent")
    if not native and (type(source) is not dict or source.get("schema") != "sim-public-intent-v1"):
        for name in ("visible", "type", "damage_per_hit", "hits"):
            fields[key + "." + name] = _cell(unsupported="Replay lacks public intent extension; move is excluded")
        return
    visible = _get(source, "intent_visible" if native else "visible")
    fields[key + ".visible"] = _cell(visible, kind=bool)
    intent = _get(source, "intent" if native else "type")
    if visible is not True:
        for name in ("type", "damage_per_hit", "hits"):
            fields[key + "." + name] = _cell(unsupported="Intent hidden" if visible is False else None)
        return
    if intent in ("DEBUG", "NONE"):
        for name in ("type", "damage_per_hit", "hits"):
            fields[key + "." + name] = _cell(unsupported="Unresolved DEBUG/NONE intent")
        return
    fields[key + ".type"] = _cell(intent, kind=str)
    if type(intent) is not str or not intent.startswith("ATTACK"):
        for name in ("damage_per_hit", "hits"):
            fields[key + "." + name] = _cell(unsupported="Not a displayed attack")
        return
    _put(fields, key + ".damage_per_hit", source, "intent_display_damage" if native else "damage_per_hit", int)
    damage = fields[key + ".damage_per_hit"]
    if damage.get("presence") == "value" and damage["value"] < 0:
        fields[key + ".damage_per_hit"] = {"presence": "invalid", "reason": "Negative displayed attack damage"}
    if native:
        multi = _get(source, "intent_is_multi")
        hits = 1 if multi is False else _get(source, "intent_display_hits") if multi is True else MISSING
    else:
        hits = _get(source, "hits")
    fields[key + ".hits"] = _cell(hits, kind=int)
    if type(hits) is int and hits <= 0:
        fields[key + ".hits"] = {"presence": "invalid", "reason": "Nonpositive attack hit count"}


def _selection(fields, payload, *, native):
    if native:
        selection = _get(payload, "selection")
        active = selection is not None if selection is not MISSING else MISSING
        if selection is None and payload.get("screen") in ("HAND_SELECT", "GRID", "CARD_REWARD"):
            active = MISSING
        public = _get(selection, "public_selection")
        fields["selection.active"] = _cell(active, kind=bool)
        for name in ("selection_reason", "num_to_select", "selected_count", "can_pick_zero", "up_to", "any_number"):
            _put(fields, "selection." + name, public, name,
                 bool if name in ("can_pick_zero", "up_to", "any_number") else str if name == "selection_reason" else int)
        _cards(fields, "selection.selected", _get(selection, "selected"), CardRegistry.load(), native=True)
    else:
        public = _get(payload, "public_selection")
        valid = type(public) is dict and public.get("schema") == "sim-public-selection-v1"
        for name in ("active", "selection_reason", "num_to_select", "selected_count", "can_pick_zero", "up_to", "any_number"):
            _put(fields, "selection." + name, public, name,
                 bool if name in ("active", "can_pick_zero", "up_to", "any_number") else str if name == "selection_reason" else int,
                 unsupported=None if valid else "Replay select_task/pick_count do not certify UI conditions")


def normalize_native(payload, registry=None):
    registry = registry or CardRegistry.load()
    f = {}
    for key in ("floor", "act", "turn"):
        _put(f, key, payload, key, int)
    p = _get(payload, "player")
    for key in ("hp", "max_hp", "block"):
        _put(f, "player." + key, p, key, int)
    for key in ("energy", "gold"):
        _put(f, "player." + key, payload, key, int)
    _powers(f, "player.powers", _get(p, "powers"), native=True)
    for key in ("hand", "discard", "exhaust", "master_deck"):
        _cards(f, key, _get(payload, key), registry, native=True, deck=key == "master_deck")
    draw = _get(payload, "draw_pile_unordered")
    cards = []
    if type(draw) is list:
        for item in draw:
            match = re.fullmatch(r"(.+)\|upgrade=(\d+)", item) if type(item) is str else None
            if not match or _card_id(match[1], registry, "draw")["presence"] != "value":
                cards = MISSING
                break
            cards.append([match[1], int(match[2])])
    else:
        cards = MISSING
    f["draw.public_multiset"] = _cell(sorted(cards) if cards is not MISSING else MISSING)
    monsters = _get(payload, "monsters")
    f["monsters.count"] = _cell(len(monsters) if type(monsters) is list else MISSING)
    if type(monsters) is list:
        for slot, m in enumerate(monsters):
            key = f"monsters[{slot}]"
            for name in ("id", "hp", "max_hp", "block", "is_dead", "is_dying", "is_escaping", "escaped", "half_dead"):
                _put(f, key + "." + name, m, name, str if name == "id" else int if name in ("hp", "max_hp", "block") else bool)
            _powers(f, key + ".powers", _get(m, "powers"), native=True)
            _intent(f, key + ".intent", m, native=True)
    c = _get(payload, "native_counters")
    for dest, source in (("attacks", "attack_cards_played_this_turn"), ("discarded", "total_discarded_this_turn")):
        _put(f, "counters." + dest, c, source, int)
    played = _get(c, "cards_played_this_turn")
    f["counters.cards"] = _cell(len(played) if type(played) is list else MISSING)
    f["counters.skills"] = _cell(sum(x["type"] == "SKILL" for x in played)
        if type(played) is list and all(type(x) is dict and type(x.get("type")) is str for x in played) else MISSING)
    _selection(f, payload, native=True)
    return f


def normalize_sim_replay(state, registry=None):
    registry = registry or CardRegistry.load()
    if type(state) is dict and "ok" in state and state["ok"] is not True:
        raise ValueError("Simulator replay response is not successful")
    if type(state) is dict and "state" in state:
        state = state["state"]
    f = {}
    active = _get(state, "in_battle")
    battle = _get(state, "battle") if active is True else MISSING
    p = _get(battle, "player") if active is True else state if active is False else MISSING
    for key in ("floor", "act"):
        _put(f, key, state, key, int)
    turn = _get(battle, "turn")
    f["turn"] = _cell(turn + 1 if type(turn) is int else MISSING, source="battle.turn+1")
    for key in ("hp", "max_hp", "block", "energy", "gold"):
        _put(f, "player." + key, p, key, int)
    _powers(f, "player.powers", _get(p, "powers"), native=False)
    for key, source in (("hand", "hand"), ("discard", "discard_pile"), ("exhaust", "exhaust_pile")):
        _cards(f, key, _get(battle, source), registry, native=False)
    _cards(f, "master_deck", _get(state, "deck"), registry, native=False, deck=True)
    draw = _get(battle, "draw_pile")
    valid = type(draw) is list and all(type(c) is dict and type(c.get("upgrades")) is int
        and c.get("id") != "Searing Blow" and _card_id(c.get("id"), registry, "draw")["presence"] == "value" for c in draw)
    f["draw.public_multiset"] = _cell(sorted([[c["id"], c["upgrades"]] for c in draw]) if valid else MISSING)
    order, monsters = _get(battle, "order"), _get(battle, "monsters")
    valid_order = (type(order) is list and type(monsters) is list and all(type(i) is int and -1 <= i < len(monsters) for i in order)
                   and len([i for i in order if i >= 0]) == len(set(i for i in order if i >= 0)))
    f["monsters.count"] = _cell(len(order) if valid_order else MISSING,
        unsupported=None if valid_order else "Original target order missing/invalid; slot order not assumed")
    if valid_order:
        for slot, index in enumerate(order):
            key = f"monsters[{slot}]"
            m = monsters[index] if index >= 0 else MISSING
            cid = _get(m, "id")
            known_id = type(cid) is str and cid in MONSTER_IDS
            f[key + ".id"] = _cell(MONSTER_IDS[cid] if known_id else MISSING,
                unsupported=None if known_id else "Original dead slot lost or monster enum mapping unreviewed")
            for name in ("hp", "max_hp", "block", "half_dead"):
                _put(f, key + "." + name, m, name, bool if name == "half_dead" else int)
            for name in ("is_dead", "is_dying", "is_escaping", "escaped"):
                f[key + "." + name] = _cell(unsupported="Replay gone does not distinguish death/escape phases")
            _powers(f, key + ".powers", _get(m, "powers"), native=False)
            _intent(f, key + ".intent", m, native=False)
    counters = _get(battle, "public_counters")
    valid_counters = type(counters) is dict and counters.get("schema") == "sim-public-counters-v1"
    for name in ("cards", "attacks", "skills", "discarded"):
        _put(f, "counters." + name, counters, name, int,
             unsupported=None if valid_counters else "Replay does not export turn-history counters")
    _selection(f, battle, native=False)
    return f


def compare_capture(capture, sim_state, *, sim_source_kind="unverified", sim_provenance=None):
    if sim_source_kind not in ("synthetic", "archived_replay", "unverified"):
        raise ValueError("Unrecognized sim source kind")
    native, sim = normalize_native(capture.payload), normalize_sim_replay(sim_state)
    rows = []
    for path in sorted(set(native) | set(sim)):
        left, right = native.get(path, _cell()), sim.get(path, _cell())
        if "unsupported" in (left["presence"], right["presence"]):
            status = "unsupported"
        elif left["presence"] != "value" or right["presence"] != "value":
            status = "unknown"
        else:
            status = "equal" if _json(left["value"]) == _json(right["value"]) else "mismatch"
        rows.append({"field": path, "status": status, "native": left, "sim": right})
    counts = Counter(row["status"] for row in rows)
    return {"schema": SCHEMA, "native_evidence": capture.evidence,
        "sim_evidence": {"source_kind": sim_source_kind, "source": sim_provenance,
                         "state_sha256": json_hash(sim_state), "independent_execution_chain_verified": False},
        "counts": {name: counts[name] for name in STATUSES}, "fields": rows,
        "observed_fields_have_no_mismatch": counts["equal"] > 0 and counts["mismatch"] == 0,
        "requested_field_coverage_complete": not (counts["unknown"] or counts["unsupported"]),
        "full_native_sim_pass": False, "final_effect_verified": False, "training_eligible": False,
        "admission_blockers": ["Simulator execution/command chain is not independently bound by this comparator",
            "Field schema is a declared partial scope, not complete game state",
            *( ["Native capture has no exact bridge/source-window binding"] if not capture.evidence.get("exact_capture_binding") else []),
            *( ["Synthetic simulator values cannot certify simulation equivalence"] if sim_source_kind == "synthetic" else []),
            *( ["Missing or unsupported requested fields remain"] if counts["unknown"] or counts["unsupported"] else [])]}
