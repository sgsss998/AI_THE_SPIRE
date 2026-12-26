"""Partial NativeCapture -> OBS4 producer. Unknown cells are None, never zero.

Only native payload and its exact bound CommunicationMod frame enter encoding.
Simulator observations are accepted by a separate comparison function. Known
mask/evidence are audit metadata, not additions to the 1761 model base.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import importlib
import json
from pathlib import Path
import re

from .backend_registry import load_backend_registry
from .build_identity import verify_backend_build
from .cost_semantics import native_to_backend_cost, MAPPING_VERSION, CURSE_MINUS_THREE_IDS
from .native_compare import (CaptureError, load_native_capture, read_json, json_hash,
                             MONSTER_IDS, POWER_IDS)
from .observation import schema, SCHEMA_SHA256, BASE_DIMENSION, BASE_OBS_VERSION, UPSTREAM_COMMIT, decode_observation
from .registry import CardRegistry, RegistryError

ROOT = Path(__file__).resolve().parents[2]
VERSION = "native-obs4-partial-v1"
SPEC = schema()
BLOCKS = {b["name"]: b for b in SPEC["base_blocks"]}
ENUMS = SPEC["enums"]
MISSING = object()
ROOMS = {"MonsterRoom": "MONSTER", "MonsterRoomElite": "ELITE", "MonsterRoomBoss": "BOSS",
         "ShopRoom": "SHOP", "RestRoom": "REST", "TreasureRoom": "TREASURE",
         "TreasureRoomBoss": "BOSS_TREASURE", "EventRoom": "EVENT"}
SYMBOLS = {"M": "MONSTER", "E": "ELITE", "B": "BOSS", "$": "SHOP", "R": "REST", "T": "TREASURE", "?": "EVENT"}
CHARACTERS = {"THE_SILENT": "SILENT", "IRONCLAD": "IRONCLAD", "DEFECT": "DEFECT", "WATCHER": "WATCHER"}
# These complete original encounter lists have no spawning/row-reuse mechanism.
# MonsterGroup.cpp constructs these rows consecutively; gameListInit retains
# that order. Other encounters need an independently authenticated row binding.
ROW_ARCHIVE = "native_runtime/compact_native_004/pilot/commands.jsonl"
ROW_ARCHIVE_SHA256 = "7b5257f5d9dbe128bfe1e19a0d3745e626f58351aa7e110c1495afd2baa1b4fe"
ROW_ENCOUNTERS = {1: (5, 26, ("Cultist",)), 2: (27, 52, ("JawWorm",)),
                  3: (53, 71, ("AcidSlime_S", "SpikeSlime_M")),
                  4: (72, 82, ("FungiBeast", "SpikeSlime_M"))}
MONSTER_NATIVE = {native: enum for enum, native in MONSTER_IDS.items()}
# Existing reviewed ID map; add only explicit native IDs, never display-name
# matching. Unreviewed status columns stay unknown even if their raw value is 0.
POWER_MAP = {key.lower(): value for key, value in POWER_IDS.items()}
POWER_MAP.update(curl_up="Curl Up")
CLASS_POWERS = {"storm": "Storm", "heatsinks": "Heatsinks", "machine_learning": "Machine Learning",
                "self_repair": "Self Repair", "mental_fortress": "MentalFortress", "rushdown": "Rushdown",
                "retain_amount": "Retain"}


class NativeEncodingError(ValueError):
    pass


def _require(condition, reason):
    if not condition:
        raise NativeEncodingError(reason)


def _mapping(value):
    return value if type(value) is dict else {}


def _string(value):
    return value if type(value) is str else None


def _list(value):
    return type(value) is list and all(type(row) is dict for row in value)


def _file(path):
    value, ref = read_json(path)
    return value, ref


def _prefix(path, index):
    data = Path(path).read_bytes()
    lines = data.splitlines(keepends=True)
    _require(type(index) is int and 0 <= index < len(lines), "command index outside archive")
    selected = lines[:index + 1]
    _require(all(line.endswith(b"\n") for line in selected), "incomplete command prefix")
    def pairs(items):
        result = {}
        for key, value in items:
            _require(key not in result, "duplicate command JSON key")
            result[key] = value
        return result
    rows = [json.loads(line, object_pairs_hook=pairs,
        parse_constant=lambda _: (_ for _ in ()).throw(NativeEncodingError("nonfinite command value"))) for line in selected]
    _require(all(type(r) is dict and type(r.get("index")) is int and r["index"] == i
                 for i, r in enumerate(rows)), "command indices are not exact/dense")
    return b"".join(selected), rows


@dataclass(frozen=True)
class NativeCell:
    index: int
    block: str
    row: int
    field: str
    value: float | None
    status: str
    source: str
    rule: str


@dataclass(frozen=True)
class NativeBaseObservation:
    values: tuple[float | None, ...]
    cells: tuple[NativeCell, ...]
    evidence: dict
    schema: str = VERSION
    base_dimension: int = BASE_DIMENSION
    training_eligible: bool = False

    @property
    def known_mask(self):
        return tuple(value is not None for value in self.values)

    @property
    def coverage(self):
        result = {}
        for block in BLOCKS:
            cells = [cell for cell in self.cells if cell.block == block]
            result[block] = dict(total=len(cells), known=sum(c.value is not None for c in cells),
                active_known=sum(c.status == "known" for c in cells),
                not_applicable=sum(c.status == "not_applicable" for c in cells),
                unknown=sum(c.value is None for c in cells))
        return result


class _Writer:
    def __init__(self):
        self.cells = []
        self.indices = {}
        for block in SPEC["base_blocks"]:
            for row in range(block["rows"]):
                for col, field in enumerate(block["fields"]):
                    index = block["offset"] + row * block["width"] + col
                    self.indices[(block["name"], row, field["name"])] = index
                    self.cells.append(NativeCell(index, block["name"], row, field["name"], None,
                        "unknown", "", "no_reviewed_public_source_or_semantic_mapping"))
        self.cells.sort(key=lambda cell: cell.index)
        _require([c.index for c in self.cells] == list(range(BASE_DIMENSION)), "schema does not cover 1761 cells")

    def put(self, block, row, field, value, source, rule="direct_public_field", *, status="known"):
        index = self.indices[(block, row, field)]
        if type(value) is bool:
            value = int(value)
        if type(value) is not int or abs(value) > 2**24:
            self.cells[index] = NativeCell(index, block, row, field, None, "unknown", source, "missing_or_wrong_typed_public_value")
            return
        self.cells[index] = NativeCell(index, block, row, field, float(value), status, source, rule)

    def unknown(self, block, row, field, source, reason):
        i = self.indices[(block, row, field)]
        self.cells[i] = NativeCell(i, block, row, field, None, "unknown", source, reason)

    def integer(self, block, row, field, value, source, rule="direct_public_integer"):
        self.put(block, row, field, value if type(value) is int else MISSING, source, rule)

    def boolean(self, block, row, field, value, source, rule="direct_public_boolean"):
        self.put(block, row, field, value if type(value) is bool else MISSING, source, rule)

    def zero_row(self, block, row, source, rule):
        for field in BLOCKS[block]["fields"]:
            self.put(block, row, field["name"], 0, source, rule, status="not_applicable")

    def zero_block(self, block, source, rule):
        for row in range(BLOCKS[block]["rows"]):
            self.zero_row(block, row, source, rule)


class NativeObservationEncoder:
    """Offline encoder with pinned metadata; never creates/steps an Env."""
    def __init__(self):
        self.registry = CardRegistry.load()
        backend = importlib.import_module("sts_env")
        verify_backend_build(backend)
        self.alignment = load_backend_registry(backend, registry=self.registry)
        receipt, receipt_ref = _file(ROOT / "contracts/backend_build.json")
        relative = "vendor/sts_lightspeed/include/constants/SaveFileMappings.h"
        raw = (ROOT / relative).read_bytes()
        _require(sha256(raw).hexdigest() == receipt["source_files_sha256"].get(relative), "native ID map source drift")
        self.ids = {}
        text = raw.decode()
        for domain in ("RelicId", "Potion", "Event", "MonsterEncounter"):
            rows = re.findall(r"\{" + domain + r"::([A-Z0-9_]+),\s*(\"(?:[^\"\\]|\\.)*\")\}", text)
            self.ids[domain] = {json.loads(label): ENUMS[domain][enum] + 1 for enum, label in rows}
        reviewed = ("src/env/Env.cpp", "src/combat/MonsterGroup.cpp", "src/combat/Monster.cpp", "src/combat/MonsterSpecific.cpp")
        self.sources = {"state_schema_sha256": SCHEMA_SHA256, "registry_sha256": self.registry.contract_sha256,
            "backend_card_ids_sha256": self.alignment.backend_card_ids_sha256, "build_receipt": receipt_ref,
            "id_map_sha256": sha256(raw).hexdigest(), "producer_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "reviewed_backend_sources": {p: receipt["source_files_sha256"]["vendor/sts_lightspeed/" + p] for p in reviewed}}
        _require(sha256((ROOT / "contracts/state_schema.json").read_bytes()).hexdigest() == SCHEMA_SHA256,
                 "schema file differs from the imported decoder; use a fresh process")
        names = ("native_observation", "native_compare", "observation", "registry", "backend_registry", "cost_semantics", "build_identity")
        paths = [ROOT / "src/silent_env" / (name + ".py") for name in names]
        paths += [ROOT / "contracts" / name for name in ("state_schema.json", "cards.json", "backend_build.json")]
        paths += [ROOT / "vendor/sts_lightspeed" / p for p in reviewed]
        paths += [ROOT / relative, Path(backend.__file__).resolve()]
        self._pinned_inputs = {p: sha256(p.read_bytes()).hexdigest() for p in paths}
        self.sources["encoding_input_sha256"] = {str(p.relative_to(ROOT)): digest for p, digest in self._pinned_inputs.items()}

    def _assert_frozen_sources(self):
        for path, expected in self._pinned_inputs.items():
            _require(sha256(path.read_bytes()).hexdigest() == expected, "encoding source drift: " + str(path))

    def _archive_row_scope(self, native, prefix, index):
        """Case-bounded row proof, not a same-name matching heuristic.

        The fixed archive binds every original CM snapshot/capture ID and the
        complete command prefix from initial encounters. Reviewed constructors
        and these exact monster classes contain no spawn/slot reuse. Unknown
        archives, modified prefixes and new encounters get no row certificate.
        """
        archive = (ROOT / ROW_ARCHIVE).read_bytes()
        if sha256(archive).hexdigest() != ROW_ARCHIVE_SHA256:
            return None
        if b"".join(archive.splitlines(keepends=True)[:index + 1]) != prefix:
            return None
        floor = native.get("floor")
        entry = ROW_ENCOUNTERS.get(floor) if type(floor) is int else None
        monsters = native.get("monsters")
        if entry is None or not entry[0] <= index <= entry[1] or not _list(monsters):
            return None
        expected = entry[2]
        if (type(native.get("act")) is not int or native["act"] != 1 or native.get("room_class") != "com.megacrit.cardcrawl.rooms.MonsterRoom" or
                [m.get("id") for m in monsters] != list(expected) or
                any(m.get("class") != "com.megacrit.cardcrawl.monsters.exordium." + mid for m, mid in zip(monsters, expected))):
            return None
        return {"schema": "native004-row-scope-v1", "archive_sha256": ROW_ARCHIVE_SHA256,
                "command_prefix_sha256": sha256(prefix).hexdigest(), "initial_command_index": entry[0],
                "floor": floor, "row_ids": list(expected), "rule": "fixed_initial_encounter_prefix_no_spawn_no_compression",
                "general_native_to_sim_row_adapter": False}

    def card(self, native_id):
        entry = self.registry.resolve(native_id)
        if entry.native_id != native_id:
            raise RegistryError("Native card alias is not canonical")
        return self.alignment.to_backend(entry.compact_id)

    def _cards(self, w, block, cards, source, *, cm_hand=None):
        if not _list(cards):
            return
        limit = BLOCKS[block]["rows"]
        _require(len(cards) <= limit, block + " exceeds OBS4 capacity; no truncation")
        for i, card in enumerate(cards):
            path = f"{source}[{i}]"
            wire = None
            try:
                wire = self.card(card.get("id"))
            except RegistryError:
                w.unknown(block, i, "id", path + ".id", "unmapped_or_noncanonical_card_id")
            else:
                w.put(block, i, "id", wire, path + ".id", "exact_native_registry_to_backend_enum_plus_one")
            up = card.get("times_upgraded")
            w.put(block, i, "upgraded", int(up > 0) if type(up) is int and up >= 0 else MISSING,
                  path + ".times_upgraded", "OBS4_boolean_upgrade_flag_not_full_upgrade_count")
            if block != "hand":
                continue
            cost = card.get("cost_for_turn")
            if wire is not None and type(cost) is int and type(card.get("id")) is str:
                shown = _mapping(card.get("public_cost"))
                text = shown.get("text")
                visible = (shown.get("schema") == "public-card-cost-v1" and shown.get("available") is True)
                agrees = visible and ((type(text) is str and re.fullmatch(r"\d+", text) is not None and int(text) == cost)
                                      or (text == "X" and cost == -1))
                static_curse = (visible and text == "" and cost == -2 and card["id"] in CURSE_MINUS_THREE_IDS and
                    card.get("is_cost_modified") is False and card.get("is_cost_modified_for_turn") is False and
                    _mapping(card.get("effect_diagnostics")).get("free_to_play_once") is False)
                if agrees or static_curse:
                    w.put(block, i, "cost_for_turn", native_to_backend_cost(card["id"], cost),
                          path + ".public_cost+cost_for_turn", MAPPING_VERSION + (":static_unmodified_curse" if static_curse else ":visible_cost_agrees"))
                else:
                    w.unknown(block, i, "cost_for_turn", path + ".public_cost+cost_for_turn",
                              "stored_cost_not_proved_by_visible_cost_or_reviewed_static_curse")
            target = _string(card.get("target"))
            if target in {"ENEMY", "SELF_AND_ENEMY", "SELF", "NONE", "ALL_ENEMY", "ALL"}:
                w.put(block, i, "requires_target", target in {"ENEMY", "SELF_AND_ENEMY"}, path + ".target", "native_target_type_requires_enemy_row")
            if _list(cm_hand) and len(cm_hand) == len(cards):
                cm = cm_hand[i]
                # UUID is compared only in acquisition evidence, never encoded.
                same = (type(card.get("uuid")) is str and cm.get("uuid") == card["uuid"] and
                        cm.get("id") == card.get("id") and type(cm.get("upgrades")) is int and cm["upgrades"] == up)
                if same:
                    w.unknown(block, i, "playable", f"cm.combat_state.hand[{i}].is_playable",
                              "CM_null_target_canUse_not_OBS4_exists_legal_target_mask;loaded_rule_attestation_not_bound")
        for i in range(len(cards), limit):
            w.zero_row(block, i, source, "complete_public_container_length_proves_padding")

    def _powers(self, w, block, row, powers, source):
        if not _list(powers) or any(type(p.get("id")) is not str or type(p.get("amount")) is not int for p in powers):
            return
        names = [p["id"] for p in powers]
        if len(set(names)) != len(names):
            return
        by_id = {p["id"]: p["amount"] for p in powers}
        for field in BLOCKS[block]["fields"]:
            name = field["name"]
            if not name.startswith("status_"):
                continue
            key = name[7:]
            native_id = POWER_MAP.get(key)
            if native_id is not None:
                w.put(block, row, name, by_id.get(native_id, 0), source,
                      "reviewed_native_power_id_amount_or_proved_absence:" + native_id)
            elif key == "invalid" and block == "player":
                w.put(block, row, name, 0, "OBS4.player.status_invalid", "wire_reserved_zero", status="not_applicable")

    def _map(self, w, cm, native):
        nodes = cm.get("map")
        if not _list(nodes):
            return
        coords = [(n.get("x"), n.get("y")) for n in nodes]
        if (any(type(x) is not int or type(y) is not int or not 0 <= x < 7 or not 0 <= y < 15 for x, y in coords)
                or len(set(coords)) != len(coords)):
            return
        # CM includes nodes with outgoing edges. A missing node with an incoming
        # edge is NOT padding (e.g. other-act topology); never trust parents=[].
        children_complete = all(_list(n.get("children")) and all(type(c.get("x")) is int and type(c.get("y")) is int
            for c in n["children"]) for n in nodes)
        incoming = {(c["x"], c["y"]) for n in nodes for c in n["children"]} if children_complete else set()
        for row in range(105):
            coord = (row % 7, row // 7)
            if children_complete and coord not in coords and coord not in incoming:
                w.zero_row("map", row, "cm.game_state.map", "CM_all_hasEdges_nodes_absent_and_not_in_any_children")
        for i, node in enumerate(nodes):
            x, y = coords[i]
            row = 7 * y + x
            symbol = SYMBOLS.get(_string(node.get("symbol")))
            w.put("map", row, "room", ENUMS["Room"][symbol] + 1 if symbol else MISSING,
                  f"cm.map[{i}].symbol", "exact_public_room_symbol")
            children = node.get("children")
            valid = _list(children) and all(type(c.get("x")) is int and type(c.get("y")) is int for c in children)
            bits = 0
            if valid and y == 14:
                valid = all(c["x"] == 3 and c["y"] in (15, 16) for c in children)
                bits = 2 if children else 0
            elif valid:
                valid = all(c["y"] == y + 1 and abs(c["x"] - x) <= 1 for c in children)
                if valid:
                    for child in children:
                        bits |= 1 << (child["x"] - x + 1)
            w.put("map", row, "edges", bits if valid else MISSING, f"cm.map[{i}].children",
                  "OBS4_top_row_unique_boss_edge_bit1" if y == 14 else "relative_x_edge_bits")
        ui = _mapping(native.get("public_ui"))
        fields = _mapping(ui.get("fields"))
        if ui.get("kind") == "MAP" and ui.get("status") == "captured":
            node = _mapping(fields.get("current_node"))
            state = _mapping(cm.get("screen_state"))
            first = state.get("first_node_chosen")
            if first is False and node.get("y") == -1 and type(node.get("y")) is int:
                for field in ("map_x", "map_y"):
                    w.put("global", 0, field, -1, "native.public_ui.current_node+bound_cm.first_node_chosen",
                          "GameContext_unselected_map_origin_minus_one_minus_one")
            elif first is True:
                for field, key in (("map_x", "x"), ("map_y", "y")):
                    w.integer("global", 0, field, node.get(key), "native.public_ui.fields.current_node." + key)
            visible = fields.get("nodes")
            if _list(visible):
                burning = [n for n in visible if n.get("has_emerald_key") is True]
                if len(burning) == 1:
                    for field, key in (("burning_elite_x", "x"), ("burning_elite_y", "y")):
                        w.integer("global", 0, field, burning[0].get(key), "native.public_ui.nodes.has_emerald_key")

    def _monsters(self, w, native, *, terminal, row_scope):
        monsters = native.get("monsters")
        if not _list(monsters):
            return
        _require(len(monsters) <= 5, "Native original list exceeds five rows; independent row binding required")
        ids = [m.get("id") for m in monsters]
        if (type(row_scope) is not dict or row_scope.get("schema") != "native004-row-scope-v1" or
                row_scope.get("row_ids") != ids or row_scope.get("floor") != native.get("floor")):
            for row in range(5):
                for field in BLOCKS["monsters"]["fields"]:
                    w.unknown("monsters", row, field["name"], "native.monsters", "canonical_row_binding_unreviewed_for_encounter")
            return
        for i, monster in enumerate(monsters):
            path = f"native.monsters[{i}]"
            w.put("monsters", i, "id", ENUMS["MonsterId"][MONSTER_NATIVE[monster["id"]]] + 1,
                  path + ".id", "reviewed_nonspawning_encounter_original_order_to_sim_rows")
            for key in ("hp", "max_hp", "block"):
                w.integer("monsters", i, key, monster.get(key), path + "." + key)
            w.boolean("monsters", i, "half_dead", monster.get("half_dead"), path + ".half_dead")
            flags = [monster.get(k) for k in ("is_dead", "is_dying", "half_dead", "is_escaping", "escaped")]
            dead = None
            if all(type(v) is bool for v in flags) and type(monster.get("hp")) is int:
                dead = monster["hp"] <= 0 or any(flags)
                w.put("monsters", i, "dead_or_escaped", dead, path,
                      "logical_unavailable_hp_or_death_animation_halfdead_escape;Monster.cpp244-257")
                w.put("monsters", i, "targetable", not dead, path, "logical_targetable_inverse_not_native_isDead_alone")
            self._powers(w, "monsters", i, monster.get("powers"), path + ".powers")
            if dead is True:
                for field in ("intent", "intent_damage", "intent_hits"):
                    w.put("monsters", i, field, 0, path, "OBS4_dead_or_escaped_has_no_displayed_intent", status="not_applicable")
            elif monster.get("intent_visible") is True and type(monster.get("intent")) is str:
                intent = monster["intent"]
                if intent in ENUMS["Intent"]:
                    w.put("monsters", i, "intent", ENUMS["Intent"][intent] + 1, path + ".intent", "preserve_displayed_intent_including_DEBUG")
                    if intent.startswith("ATTACK"):
                        damage = monster.get("intent_display_damage")
                        w.integer("monsters", i, "intent_damage", damage if type(damage) is int and damage >= 0 else MISSING,
                                  path + ".intent_display_damage")
                        multi = monster.get("intent_is_multi")
                        hits = 1 if multi is False else monster.get("intent_display_hits") if multi is True else MISSING
                        w.integer("monsters", i, "intent_hits", hits if type(hits) is int and hits > 0 else MISSING,
                                  path + ".intent_is_multi/intent_display_hits", "single_visible_attack_is_one_hit")
                    else:
                        for field in ("intent_damage", "intent_hits"):
                            w.put("monsters", i, field, 0, path + ".intent", "OBS4_nonattack_has_no_damage_number", status="not_applicable")
            else:
                # Especially at terminal: do not copy the simulator's still
                # stored attack intent into a native hidden-intent observation.
                for field in ("intent", "intent_damage", "intent_hits"):
                    w.unknown("monsters", i, field, path + ".intent_visible",
                              "terminal_intent_not_displayed" if terminal else "native_intent_not_publicly_visible")
        for i in range(len(monsters), 5):
            w.zero_row("monsters", i, "native.monsters", "reviewed_nonspawning_complete_list_padding")

    def _encode(self, native, raw, evidence):
        """Internal conversion seam. Public API only accepts reverified archives."""
        self._assert_frozen_sources()
        w = _Writer()
        cm = _mapping(raw.get("game_state"))
        player = _mapping(native.get("player"))
        phase = _string(native.get("room_phase"))
        cm_screen = _string(cm.get("screen_type"))
        battle = True if phase == "COMBAT" else False if phase in {"EVENT", "COMPLETE", "INCOMPLETE"} else None
        terminal = _string(native.get("screen")) in {"DEATH", "VICTORY"} or cm_screen == "GAME_OVER"
        for name in ("hp", "max_hp"):
            w.integer("global", 0, name, player.get(name), "native.player." + name)
        for name in ("gold", "floor", "act"):
            w.integer("global", 0, name, native.get(name), "native." + name)
        w.integer("global", 0, "ascension", cm.get("ascension_level"), "bound_cm.ascension_level")
        w.boolean("global", 0, "in_battle", battle, "native.room_phase", "COMBAT_room_phase_includes_terminal_combat")
        if battle is True:
            w.put("global", 0, "screen", ENUMS["ScreenState"]["BATTLE"], "native.room_phase", "OBS4_inBattle_coarse_screen")
        else:
            screen_map = {"MAP": "MAP_SCREEN", "REST": "REST_ROOM", "SHOP_SCREEN": "SHOP_ROOM",
                          "TREASURE": "TREASURE_ROOM", "BOSS_REWARD": "BOSS_RELIC_REWARDS", "EVENT": "EVENT_SCREEN"}
            screen = screen_map.get(cm_screen)
            if screen:
                w.put("global", 0, "screen", ENUMS["ScreenState"][screen], "bound_cm.screen_type", "coarse_screen_only_choices_not_claimed_equivalent")
        room = ROOMS.get(_string(cm.get("room_type")))
        if room:
            w.put("global", 0, "room", ENUMS["Room"][room] + 1, "bound_cm.room_type", "room_class_to_symbol_domain")
        if cm_screen == "EVENT":
            event = _string(_mapping(cm.get("screen_state")).get("event_id"))
            if event == "Neow Event":
                event = "NEOW"  # no string table entry; explicit public event class
                value = ENUMS["Event"].get(event)
                w.put("global", 0, "event", value + 1 if value is not None else MISSING, "bound_cm.screen_state.event_id", "Neow_Event_to_NEOW")
            else:
                w.put("global", 0, "event", self.ids["Event"].get(event, MISSING), "bound_cm.screen_state.event_id", "exact_event_id_map")
        elif battle is True or cm_screen in {"MAP", "REST", "SHOP_SCREEN", "COMBAT_REWARD", "GAME_OVER"}:
            w.put("global", 0, "event", 0, "bound_cm.screen_type", "no_current_event_wire_padding", status="not_applicable")
        keys = _mapping(native.get("public_run_keys"))
        if keys.get("schema") == "public-run-keys-v1" and keys.get("available") is True:
            for field, key in (("red_key", "ruby"), ("green_key", "emerald"), ("blue_key", "sapphire")):
                w.boolean("global", 0, field, keys.get(key), "native.public_run_keys." + key)
        boss = _mapping(native.get("public_map_boss"))
        if boss.get("status") == "verified_current_map_icon" and boss.get("publicly_inspectable") is True:
            w.put("global", 0, "boss", self.ids["MonsterEncounter"].get(_string(boss.get("id")), MISSING),
                  "native.public_map_boss", "current_public_map_icon_exact_ID_not_hidden_boss_list")
        potions = native.get("potions")
        if _list(potions):
            _require(len(potions) <= 5, "potion capacity overflow")
            w.put("global", 0, "potion_capacity", len(potions), "native.potions", "complete_slot_count")
            for i in range(5):
                if i >= len(potions):
                    w.put("global", 0, "potion_" + str(i), 0, "native.potions", "beyond_actual_slot_capacity", status="not_applicable")
                else:
                    pid = _string(potions[i].get("id"))
                    w.put("global", 0, "potion_" + str(i), 0 if pid == "Potion Slot" else self.ids["Potion"].get(pid, MISSING),
                          f"native.potions[{i}].id", "preserve_original_slot_and_explicit_Potion_Slot_empty")
        self._cards(w, "deck", native.get("master_deck"), "native.master_deck")
        if _list(native.get("master_deck")):
            w.put("global", 0, "deck_count", len(native["master_deck"]), "native.master_deck", "complete_container_count")
        relics = native.get("relics")
        if _list(relics):
            _require(len(relics) <= 40, "relic overflow; no truncation")
            w.put("global", 0, "relic_count", len(relics), "native.relics", "complete_container_count")
            for i, relic in enumerate(relics):
                w.put("relics", i, "id", self.ids["RelicId"].get(_string(relic.get("id")), MISSING), f"native.relics[{i}].id", "exact_native_relic_id_pickup_order")
                counter = relic.get("counter")
                if relic.get("id") == "Ring of the Snake" and type(counter) is int and counter == -1:
                    w.put("relics", i, "counter", 0, f"native.relics[{i}].counter",
                          "Ring_of_the_Snake_no_displayed_counter;OBS4_default_minus_one_plus_one")
                else:
                    w.unknown("relics", i, "counter", f"native.relics[{i}].counter",
                              "shownRelicCounter_has_relic_specific_rules_not_yet_mapped")
            for i in range(len(relics), 40):
                w.zero_row("relics", i, "native.relics", "complete_relic_count_proves_padding")
        self._map(w, cm, native)
        if terminal:
            victory = _mapping(cm.get("screen_state")).get("victory")
            w.put("global", 0, "outcome", ENUMS["GameOutcome"]["PLAYER_VICTORY" if victory else "PLAYER_LOSS"]
                  if type(victory) is bool else MISSING, "bound_cm.GAME_OVER.victory", "loss_zero_is_not_unknown")
        elif raw.get("in_game") is True and player.get("is_dead") is False:
            w.put("global", 0, "outcome", ENUMS["GameOutcome"]["UNDECIDED"], "native.player.is_dead+bound_cm.in_game", "nonterminal_public_run")
        cc = CHARACTERS.get(_string(cm.get("class")))
        w.put("class", 0, "character", ENUMS["CharacterClass"][cc] + 1 if cc else MISSING, "bound_cm.class", "all_character_registry_retained")
        if battle is False:
            for block in ("player", "monsters", "hand", "draw", "discard", "exhaust"):
                w.zero_block(block, "native.room_phase", "OBS4_noncombat_block_inapplicable_zero_not_stale_native_piles")
            for field in BLOCKS["class"]["fields"][1:]:
                w.put("class", 0, field["name"], 0, "native.room_phase", "OBS4_class_combat_fields_inapplicable", status="not_applicable")
            for name in ("selection_task", "selection_required", "selection_count"):
                if cm_screen in {"MAP", "COMBAT_REWARD", "CARD_REWARD", "REST", "SHOP_SCREEN", "BOSS_REWARD"}:
                    w.put("global", 0, name, 0, "bound_cm.screen_type", "no_grid_selection_wire_zero", status="not_applicable")
        elif battle is True:
            self._combat(w, native, cm, terminal=terminal, row_scope=evidence.get("monster_row_scope"))
        # match_first and selection task cache have no native semantic producer.
        # Chest/reward subwindows and all unreviewed choices stay unknown.
        if cm_screen in {"EVENT", "MAP", "NONE", "CARD_REWARD", "COMBAT_REWARD", "GRID", "HAND_SELECT", "REST", "SHOP_SCREEN", "GAME_OVER", "BOSS_REWARD"}:
            w.put("global", 0, "chest_size_plus_one", 0, "bound_cm.screen_type", "not_a_chest_screen", status="not_applicable")
        cells = tuple(w.cells)
        self._assert_frozen_sources()
        return NativeBaseObservation(tuple(c.value for c in cells), cells,
            {**evidence, "encoding_sources": self.sources, "native_only_encoding": True,
             "simulator_values_used_for_encoding": False, "full_base_certified": False})

    def _combat(self, w, native, cm, *, terminal, row_scope):
        p = _mapping(native.get("player"))
        combat = _mapping(cm.get("combat_state"))
        for key in ("hp", "max_hp", "block"):
            w.integer("player", 0, key, p.get(key), "native.player." + key)
        w.integer("player", 0, "energy", native.get("energy"), "native.energy")
        turn = native.get("turn")
        w.integer("player", 0, "turn", turn - 1 if type(turn) is int and turn >= 1 else MISSING,
                  "native.turn", "native_one_based_to_engine_zero_based_combat_turn")
        self._powers(w, "player", 0, p.get("powers"), "native.player.powers")
        hand = native.get("hand")
        self._cards(w, "hand", hand, "native.hand", cm_hand=combat.get("hand"))
        if _list(hand):
            w.put("player", 0, "hand_count", len(hand), "native.hand", "complete_container_count")
            for i, card in enumerate(hand):
                retain, innate = card.get("retain"), card.get("self_retain")
                w.boolean("class", 0, f"hand_{i}_retain", retain or innate if type(retain) is bool and type(innate) is bool else MISSING,
                          f"native.hand[{i}].retain/self_retain", "visible_retained_or_self_retain")
            for i in range(len(hand), 10):
                w.put("class", 0, f"hand_{i}_retain", 0, "native.hand", "absent_hand_slot", status="not_applicable")
        for block in ("discard", "exhaust"):
            self._cards(w, block, native.get(block), "native." + block)
        draw = native.get("draw_pile_unordered")
        if type(draw) is list:
            cards = []
            valid = True
            for item in draw:
                match = re.fullmatch(r"(.+)\|upgrade=(\d+)", item) if type(item) is str else None
                if not match:
                    valid = False
                    break
                try:
                    wire = self.card(match[1])
                except RegistryError:
                    valid = False
                    break
                cards.append((wire, int(match[2]) > 0, {"id": match[1], "times_upgraded": int(match[2])}))
            if valid:
                cards.sort(key=lambda c: (c[0], c[1]))
                self._cards(w, "draw", [c[2] for c in cards], "native.draw_pile_unordered_sorted_by_backend_ID_upgrade")
                w.put("player", 0, "draw_count", len(cards), "native.draw_pile_unordered", "unordered_public_multiset_count")
        self._monsters(w, native, terminal=terminal, row_scope=row_scope)
        boundary = _mapping(native.get("decision_boundary"))
        if (boundary.get("schema") == "native-decision-boundary-v1" and boundary.get("admissible") is True and
                boundary.get("kind") == "COMBAT_WAIT" and native.get("selection", MISSING) is None and
                native.get("screen") == "NONE" and native.get("screen_up") is False):
            w.put("player", 0, "input_state", 1, "native.decision_boundary", "verified_normal_player_input_boundary")
        # Plain battle with no choice UI: all choice rows are defined zeros in
        # OBS4. Active HAND/GRID layout is not guessed from CM dense choices.
        if native.get("selection", MISSING) is None and native.get("screen") == "NONE":
            w.zero_block("choices", "native.selection+screen", "no_active_public_selection_in_battle")
            if _list(hand):
                for i in range(len(hand)):
                    w.put("hand", i, "selected", 0, "native.selection+screen", "no_selected_hand_cards", status="not_applicable")
        powers = p.get("powers")
        if _list(powers) and all(type(x.get("id")) is str and type(x.get("amount")) is int for x in powers):
            amounts = {x["id"]: x["amount"] for x in powers}
            if len(amounts) == len(powers):
                for field, pid in CLASS_POWERS.items():
                    w.put("class", 0, field, amounts.get(pid, 0), "native.player.powers", "explicit_public_power_id_or_absence:" + pid)
        # Orb capacity, stance and Nightmare copies need a reviewed public
        # producer. An empty diagnostic list alone does not fill these fields.


def encode_archived_point(point_directory, *, command_prefix=None, encoder=None):
    """Load and reverify one captured command/settlement boundary from disk."""
    point = Path(point_directory)
    match = re.fullmatch(r"(\d{4})(_settled)?", point.name)
    _require(match is not None, "point must use a four-digit archive boundary name")
    index = int(match[1])
    pilot = point.parent.parent
    command_prefix = Path(command_prefix) if command_prefix is not None else pilot / "commands.jsonl"
    prefix, rows = _prefix(command_prefix, index)
    command = rows[-1]
    snapshot, snapshot_ref = _file(point / "bridge_snapshot.json")
    report, _ = _file(point / "comparison.json")
    exact = report["exact_native_capture"]
    capture = load_native_capture(point / "native_prefix.jsonl", exact["capture_id"],
                                  bridge_log=point / "bridge_prefix.jsonl", scope=exact["source_scope"])
    _require(capture.evidence.get("exact_capture_binding") is True, "exact native/CM capture binding required")
    archived_native, _ = _file(point / "native_payload.json")
    _require(json_hash(capture.payload) == json_hash(archived_native), "native payload differs from reverified native bracket")
    _require(type(snapshot) is dict and snapshot.get("session") == capture.evidence["bridge_session"] and
             type(snapshot.get("sequence")) is int and snapshot["sequence"] == capture.evidence["bridge_sequence"] and
             json_hash(snapshot.get("raw")) == snapshot.get("raw_hash") == capture.evidence["bridge_raw_sha256"],
             "snapshot does not bind the exact CM raw")
    if match[2]:
        settlement, settlement_ref = _file(pilot / "settlements" / f"{index:04d}.json")
        _require(settlement.get("status") == "completed" and settlement.get("policy_action_repeated") is False and
                 type(settlement.get("command_index")) is int and settlement["command_index"] == index and
                 json_hash(settlement.get("before")) == json_hash(command.get("snapshot")) and json_hash(settlement.get("snapshot")) == json_hash(snapshot) and
                 settlement.get("command_request_id") == command.get("request_id") and type(command.get("request_id")) is str and
                 snapshot["session"] == command["snapshot"]["session"] and snapshot["sequence"] > command["snapshot"]["sequence"],
                 "settled snapshot does not bind this exact command and later query")
    else:
        settlement_ref = None
        _require(json_hash(snapshot) == json_hash(command.get("snapshot")), "native point is not this command's recorded snapshot")
    evidence = dict(capture=capture.evidence, point=point.name, command_index=index,
        command_prefix_sha256=sha256(prefix).hexdigest(), command_prefix_bytes=len(prefix),
        snapshot=snapshot_ref, settlement=settlement_ref)
    encoder = encoder or NativeObservationEncoder()
    evidence["monster_row_scope"] = encoder._archive_row_scope(capture.payload, prefix, index)
    result = encoder._encode(capture.payload, snapshot["raw"], evidence)
    _require(_prefix(command_prefix, index)[0] == prefix, "command prefix drifted while encoding")
    return result


def compare_archived_point(point_directory, replay_directory, *, command_prefix=None, encoder=None):
    """Compare only after Native encoding. The sim never supplies Native cells."""
    native = encode_archived_point(point_directory, command_prefix=command_prefix, encoder=encoder)
    index = native.evidence["command_index"]
    replay = Path(replay_directory)
    prefix, _ = _prefix(replay.parent / "commands_prefix.jsonl", index)
    _require(sha256(prefix).hexdigest() == native.evidence["command_prefix_sha256"], "sim/native command prefixes differ")
    envelope, sim_ref = _file(replay / "public_observation.json")
    _require(envelope.get("schema") == "replay-public-observation-v1" and type(envelope.get("command_index")) is int and
             envelope["command_index"] == index and type(envelope.get("layout_source_obs_version")) is int and
             envelope["layout_source_obs_version"] == BASE_OBS_VERSION and
             json_hash(envelope.get("query")) == json_hash({"op": "env", "a": -1, "obs": True}), "wrong public replay point/layout/query")
    sim = decode_observation(envelope.get("obs"), obs_version=BASE_OBS_VERSION, upstream_commit=UPSTREAM_COMMIT)
    blocks = {}
    mismatches = []
    unknown = []
    for name, coverage in native.coverage.items():
        blocks[name] = {**coverage, "equal": 0, "mismatch": 0}
    for cell, actual in zip(native.cells, sim.base):
        if cell.value is None:
            unknown.append(dict(index=cell.index, field=f"{cell.block}[{cell.row}].{cell.field}", reason=cell.rule, source=cell.source))
        else:
            status = "equal" if cell.value == actual else "mismatch"
            blocks[cell.block][status] += 1
            if status == "mismatch":
                mismatches.append(dict(index=cell.index, field=f"{cell.block}[{cell.row}].{cell.field}",
                    native=cell.value, sim=actual, native_source=cell.source, rule=cell.rule))
    return dict(schema="native-obs4-comparison-v1", point=native.evidence["point"], command_index=index,
        source=native.evidence, simulator_source=sim_ref, blocks=blocks,
        totals={key: sum(block[key] for block in blocks.values()) for key in ("total", "known", "active_known", "not_applicable", "equal", "mismatch", "unknown")},
        mismatches=mismatches, unknown=unknown, native_values=native.values,
        native_known_mask=native.known_mask, known_mask_is_audit_metadata_only=True,
        simulator_used_for_native_encoding=False, full_base_pass=False, training_eligible=False)
