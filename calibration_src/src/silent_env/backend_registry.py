"""Exact native-ID bridge between lightspeed enum+1 and compact card IDs.

No alias repair is performed on backend metadata. Observation ID 0 is padding;
enum INVALID=0 becomes observation ID 1 and is explicitly rejected.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import importlib
import json
import math
from numbers import Integral, Real
from types import MappingProxyType
from typing import Mapping, Sequence

from .registry import CardRegistry, CardEntry, RegistryError


SCHEMA = "backend-card-alignment-v1"


class BackendRegistryMismatch(RegistryError):
    def __init__(self, details: dict):
        self.details = details
        super().__init__("Backend card registry mismatch: " +
                         json.dumps(details, ensure_ascii=False, sort_keys=True))


class InvalidBackendCardId(RegistryError):
    pass


def _exact_int(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise InvalidBackendCardId(f"Expected an integer card ID, got {value!r}")
    return int(value)


@dataclass(frozen=True)
class BackendCardAlignment:
    registry: CardRegistry
    backend_card_ids: tuple[str, ...]
    backend_card_ids_sha256: str
    backend_to_compact: Mapping[int, int]
    compact_to_backend: Mapping[int, int]

    def to_compact(self, encoded_backend_id: int) -> int:
        """Map enum+1 card IDs, preserving padding 0 but rejecting INVALID 1."""
        value = _exact_int(encoded_backend_id)
        if value == 0:
            return 0
        try:
            return self.backend_to_compact[value]
        except KeyError as exc:
            raise InvalidBackendCardId(f"Invalid backend card observation ID: {value}") from exc

    def to_backend(self, compact_id: int) -> int:
        """Map compact card IDs to enum+1; 0 remains padding."""
        value = _exact_int(compact_id)
        if value == 0:
            return 0
        try:
            return self.compact_to_backend[value]
        except KeyError as exc:
            raise InvalidBackendCardId(f"Invalid compact card ID: {value}") from exc

    def from_observation(self, encoded_backend_id: Real) -> int:
        """Accept exact integral float observations; never truncate fractional IDs."""
        if isinstance(encoded_backend_id, bool) or not isinstance(encoded_backend_id, Real):
            raise InvalidBackendCardId("Observation card ID must be a real numeric scalar")
        if isinstance(encoded_backend_id, Integral):
            return self.to_compact(encoded_backend_id)
        number = float(encoded_backend_id)
        if not math.isfinite(number) or not number.is_integer():
            raise InvalidBackendCardId(f"Non-integral observation card ID: {encoded_backend_id!r}")
        return self.to_compact(int(number))

    def enum_to_compact(self, enum_id: int) -> int:
        """Raw enum has no padding: enum 0 is INVALID, not a card."""
        value = _exact_int(enum_id)
        if value <= 0:
            raise InvalidBackendCardId(f"Invalid raw backend enum: {value}")
        return self.to_compact(value + 1)

    def compact_to_enum(self, compact_id: int) -> int:
        value = _exact_int(compact_id)
        if value <= 0:
            raise InvalidBackendCardId("Padding has no raw card enum")
        return self.to_backend(value) - 1

    def card_for_backend_id(self, encoded_backend_id: int) -> CardEntry:
        compact_id = self.to_compact(encoded_backend_id)
        if compact_id == 0:
            raise InvalidBackendCardId("Padding is not a card")
        return self.registry.by_compact_id(compact_id)

    def report(self) -> dict:
        return {
            "schema": SCHEMA,
            "passed": True,
            "scope": "exact native IDs and numbering only; not gameplay verification",
            "registry_contract_sha256": self.registry.contract_sha256,
            "backend_card_ids_sha256": self.backend_card_ids_sha256,
            "counts": {"backend_entries_including_invalid": len(self.backend_card_ids),
                       "native_cards": len(self.backend_to_compact),
                       "missing": 0, "extra_real_cards": 0, "duplicates": 0,
                       "aliases_applied": 0},
            "numbering": {"backend_enum_invalid": 0,
                          "backend_observation_padding": 0,
                          "backend_observation_invalid_rejected": 1,
                          "backend_observation_card_range": [2, 371],
                          "compact_card_range": [1, 370], "compact_padding": 0},
            "rows": [{"native_id": native_id, "sim_enum": enum_id,
                      "sim_enum_plus_one": enum_id + 1,
                      "compact_id": self.backend_to_compact[enum_id + 1]}
                     for enum_id, native_id in enumerate(self.backend_card_ids) if enum_id],
        }


def align_backend_cards(card_ids: Sequence[str],
                        registry: CardRegistry | None = None) -> BackendCardAlignment:
    """Require an exact full native-ID bijection; report aliases without accepting them."""
    registry = registry or CardRegistry.load()
    if not isinstance(card_ids, (list, tuple)) or any(type(x) is not str or not x for x in card_ids):
        raise BackendRegistryMismatch({"reason": "CARD_IDS must be a list/tuple of nonempty strings"})
    ids = tuple(card_ids)
    counts = Counter(ids)
    expected = {c.native_id: c for c in registry.cards}
    actual = set(ids) - {"INVALID"}
    missing, extra = sorted(set(expected) - actual), sorted(actual - set(expected))
    duplicates = sorted(name for name, count in counts.items() if count != 1)
    invalid_layout = not ids or ids[0] != "INVALID" or counts["INVALID"] != 1
    if missing or extra or duplicates or invalid_layout or len(ids) != len(expected) + 1:
        alias_candidates = {}
        for label in extra:
            try:
                alias_candidates[label] = registry.resolve(label).native_id
            except RegistryError:
                pass
        raise BackendRegistryMismatch({
            "backend_count": len(ids), "expected_count_including_invalid": len(expected) + 1,
            "missing_native_ids": missing, "extra_backend_ids": extra,
            "duplicate_labels": duplicates, "invalid_sentinel_layout": invalid_layout,
            "alias_candidates_not_applied": alias_candidates,
        })
    forward = {enum_id + 1: expected[native_id].compact_id
               for enum_id, native_id in enumerate(ids) if enum_id}
    reverse = {compact_id: backend_id for backend_id, compact_id in forward.items()}
    if len(forward) != 370 or len(reverse) != 370:
        raise BackendRegistryMismatch({"reason": "Not a 370-card bijection"})
    fingerprint = hashlib.sha256(json.dumps(ids, ensure_ascii=False,
        separators=(",", ":")).encode("utf-8")).hexdigest()
    return BackendCardAlignment(registry, ids, fingerprint,
                                MappingProxyType(forward), MappingProxyType(reverse))


def load_backend_registry(module=None, registry: CardRegistry | None = None) -> BackendCardAlignment:
    """Read only the compiled module's metadata; never create or step an environment."""
    if module is None:
        module = importlib.import_module("sts_env")
    if not hasattr(module, "CARD_IDS"):
        raise BackendRegistryMismatch({"reason": "Compiled backend has no CARD_IDS"})
    return align_backend_cards(module.CARD_IDS, registry)
