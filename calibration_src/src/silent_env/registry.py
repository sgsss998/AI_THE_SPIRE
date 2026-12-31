"""Versioned native card IDs; recognition is separate from training scope.

Compact IDs are positive, frozen registry identifiers, not lightspeed enum IDs.
Zero is reserved for padding by consumers and never resolves to a card.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from types import MappingProxyType
from typing import Mapping


DEFAULT_CONTRACT = Path(__file__).resolve().parents[2] / "contracts" / "cards.json"
SCHEMA = "silent-card-registry-v1"


class RegistryError(ValueError):
    """Invalid registry, ID or unresolved legacy record."""


class InvalidRegistryError(RegistryError):
    pass


class UnknownCardError(RegistryError):
    pass


class InvalidCompactIdError(RegistryError):
    pass


class UnresolvedLegacyCardError(RegistryError):
    pass


def normalize_id(value: str) -> str:
    """Preserve the old normalization, without fuzzy or punctuation matching."""
    if not isinstance(value, str) or not value.strip():
        raise UnknownCardError("A non-empty card ID string is required")
    return re.sub(r"[\s_]+", "_", value.strip().lower())


@dataclass(frozen=True)
class CardEntry:
    compact_id: int
    native_id: str
    display_name: str
    color: str
    type: str
    rarity: str
    native_class: str
    category: str
    expected_silent_scope: bool
    aliases: tuple[str, ...]
    legacy_indices: tuple[int, ...]


@dataclass(frozen=True)
class LegacyCardEntry:
    old_index: int
    old_label: str
    status: str
    native_id: str | None
    compact_id: int | None


def _integer(value: object) -> bool:
    return type(value) is int


class CardRegistry:
    """Read-only registry; foreign-color recognition never filters game pools."""

    def __init__(self, document: dict, *, contract_sha256: str | None = None):
        try:
            self._initialize(document)
        except (KeyError, TypeError, AttributeError) as exc:
            raise InvalidRegistryError(f"Malformed registry: {exc}") from exc
        self.contract_sha256 = contract_sha256 or hashlib.sha256(
            json.dumps(document, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":")).encode("utf-8")
        ).hexdigest()

    @classmethod
    def load(cls, path: str | Path = DEFAULT_CONTRACT) -> "CardRegistry":
        raw = Path(path).read_bytes()
        try:
            doc = json.loads(raw)
        except (ValueError, UnicodeDecodeError) as exc:
            raise InvalidRegistryError("Contract is not valid JSON") from exc
        return cls(doc, contract_sha256=hashlib.sha256(raw).hexdigest())

    def _initialize(self, doc: dict) -> None:
        if doc["schema"] != SCHEMA:
            raise InvalidRegistryError("Unsupported card registry schema")
        contract = doc["compact_id_contract"]
        if (contract["first"] != 1 or contract["last"] != 370
                or type(contract["padding_id"]) is not int
                or contract["padding_id"] != 0
                or contract["unknown_id"] is not None):
            raise InvalidRegistryError("Compact ID contract differs from v1")
        cards: list[CardEntry] = []
        by_name: dict[str, CardEntry] = {}
        by_id: dict[int, CardEntry] = {}
        by_native: dict[str, CardEntry] = {}
        for row in doc["cards"]:
            if (not _integer(row["compact_id"]) or row["compact_id"] <= 0
                    or type(row["expected_silent_scope"]) is not bool
                    or not isinstance(row["aliases"], list)
                    or not isinstance(row["legacy_indices"], list)):
                raise InvalidRegistryError("Invalid card ID, scope or aliases")
            for key in ("native_id", "display_name", "color", "type", "rarity",
                        "native_class", "category"):
                if not isinstance(row[key], str) or not row[key]:
                    raise InvalidRegistryError(f"Missing card field {key}")
            card = CardEntry(**{**row, "aliases": tuple(row["aliases"]),
                                "legacy_indices": tuple(row["legacy_indices"])})
            if card.compact_id in by_id or card.native_id in by_native:
                raise InvalidRegistryError("Duplicate compact or native card ID")
            scope = card.color in {"GREEN", "COLORLESS", "CURSE"}
            category = ("status" if card.type == "STATUS" else
                        {"GREEN": "silent", "COLORLESS": "colorless",
                         "CURSE": "curse"}.get(card.color, "other_class"))
            if scope != card.expected_silent_scope or category != card.category:
                raise InvalidRegistryError("Card scope/category contradicts native metadata")
            for name in (card.native_id, *card.aliases):
                try:
                    normalized = normalize_id(name)
                except UnknownCardError as exc:
                    raise InvalidRegistryError("Invalid alias") from exc
                prior = by_name.get(normalized)
                if prior is not None and prior.native_id != card.native_id:
                    raise InvalidRegistryError(f"Ambiguous alias: {name}")
                by_name[normalized] = card
            cards.append(card)
            by_id[card.compact_id] = card
            by_native[card.native_id] = card
        if len(cards) != 370 or set(by_id) != set(range(1, 371)):
            raise InvalidRegistryError("v1 requires exactly 370 contiguous native IDs")
        if [by_id[i].native_id for i in range(1, 371)] != sorted(by_native):
            raise InvalidRegistryError("v1 compact ID ordering has changed")
        colors = Counter(c.color for c in cards)
        expected_colors = {"GREEN": 75, "RED": 75, "BLUE": 75,
                           "PURPLE": 75, "COLORLESS": 56, "CURSE": 14}
        if colors != expected_colors or doc["counts"]["by_color"] != expected_colors:
            raise InvalidRegistryError("Native card color counts differ from v1")
        if (doc["counts"]["cards"] != len(cards)
                or doc["counts"]["expected_silent_scope"] != 145
                or sum(c.expected_silent_scope for c in cards) != 145
                or Counter(c.category for c in cards) != doc["counts"]["by_category"]):
            raise InvalidRegistryError("Registry count metadata is inconsistent")
        legacy: list[LegacyCardEntry] = []
        rejected: dict[str, LegacyCardEntry] = {}
        for row in doc["legacy_entries"]:
            item = LegacyCardEntry(**row)
            if not _integer(item.old_index) or item.old_index != len(legacy):
                raise InvalidRegistryError("Legacy indices must preserve original order")
            label = normalize_id(item.old_label)
            if item.status in {"native", "alias"}:
                if (not _integer(item.compact_id) or item.compact_id not in by_id
                        or by_id[item.compact_id].native_id != item.native_id
                        or by_name.get(label) != by_id[item.compact_id]):
                    raise InvalidRegistryError("Legacy identity/compact ID mismatch")
            elif item.status in {"reserved_unknown", "unresolved"}:
                if item.native_id is not None or item.compact_id is not None or label in by_name:
                    raise InvalidRegistryError("Unresolved legacy record was silently resolved")
                rejected[label] = item
            else:
                raise InvalidRegistryError("Unrecognized legacy migration status")
            legacy.append(item)
        if len(legacy) != 144:
            raise InvalidRegistryError("All 144 legacy rows must be preserved")
        for card in cards:
            expected = tuple(x.old_index for x in legacy if x.native_id == card.native_id)
            if (any(not _integer(i) for i in card.legacy_indices)
                    or card.legacy_indices != expected):
                raise InvalidRegistryError("Card legacy index provenance is inconsistent")
        self.cards = tuple(sorted(cards, key=lambda c: c.compact_id))
        self.legacy_entries = tuple(legacy)
        self._by_name: Mapping[str, CardEntry] = MappingProxyType(by_name)
        self._by_id: Mapping[int, CardEntry] = MappingProxyType(by_id)
        self._rejected = MappingProxyType(rejected)

    def resolve(self, native_id_or_alias: str) -> CardEntry:
        key = normalize_id(native_id_or_alias)
        if key in self._rejected:
            item = self._rejected[key]
            raise UnresolvedLegacyCardError(
                f"Legacy card {item.old_label!r} (index {item.old_index}) is {item.status}")
        try:
            return self._by_name[key]
        except KeyError as exc:
            raise UnknownCardError(f"Unknown card ID: {native_id_or_alias!r}") from exc

    def by_compact_id(self, compact_id: int) -> CardEntry:
        if not _integer(compact_id) or compact_id not in self._by_id:
            raise InvalidCompactIdError(f"Not a card compact ID: {compact_id!r}")
        return self._by_id[compact_id]

    def from_legacy_index(self, old_index: int) -> CardEntry:
        if not _integer(old_index) or not 0 <= old_index < len(self.legacy_entries):
            raise UnresolvedLegacyCardError(f"Invalid legacy card index: {old_index!r}")
        item = self.legacy_entries[old_index]
        if item.compact_id is None:
            raise UnresolvedLegacyCardError(
                f"Legacy card {item.old_label!r} (index {old_index}) is {item.status}")
        return self.by_compact_id(item.compact_id)

    def compact_id(self, native_id_or_alias: str) -> int:
        return self.resolve(native_id_or_alias).compact_id


def load_card_registry(path: str | Path = DEFAULT_CONTRACT) -> CardRegistry:
    return CardRegistry.load(path)
