"""Same-call, source-bound audit supplements. No native/publicity admission.

Only actual counts, provably empty groups, narrow static deck facts, and
explicit current hand/pile choice references are published as source-observed.
Raw dynamics and candidate history claims are never promoted to public facts.
"""
from dataclasses import dataclass
from hashlib import sha256
from importlib import import_module
from importlib.machinery import ExtensionFileLoader
from importlib.util import find_spec
import inspect
import json
from pathlib import Path
import sys
from types import MappingProxyType, ModuleType
from typing import Mapping

from .build_identity import verify_backend_build
from .observation import (BASE_OBS_VERSION, EXTRA_SCHEMA_VERSION, UPSTREAM_COMMIT, SCHEMA_SHA256,
                          OBSERVATION_DIMENSION,
                          base_observation_digest, decode_observation, schema)

ROOT = Path(__file__).resolve().parents[2]
PRODUCER_SCHEMA = "silent-supplement-producer-v2"
_IMPORTED_SOURCE_SHA256 = sha256(Path(__file__).read_bytes()).hexdigest()
_SAFE_ZERO_MISC = frozenset(("STRIKE_GREEN", "DEFEND_GREEN", "NEUTRALIZE", "SURVIVOR", "ASCENDERS_BANE"))


class SupplementError(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise SupplementError(message)


def _plain(value):
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if hasattr(value, "tolist"):
        return _plain(value.tolist())
    return value


def _digest(value):
    return sha256(json.dumps(_plain(value), sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _freeze(value):
    if isinstance(value, Mapping):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(v) for v in value)
    return value


def _file_identity(path):
    st = path.stat()
    return str(path.resolve()), st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


class _FileFreeze:
    """Invocation-local owner; fast identity checks, optional full audit hashes."""
    def __init__(self, paths):
        self.files = {}
        for path in paths:
            path = Path(path).absolute()
            before = _file_identity(path)
            digest = sha256(path.read_bytes()).hexdigest()
            _require(before == _file_identity(path), "source changed during initial hashing")
            self.files[path] = (before, digest)

    def check(self, strict=False):
        for path, (identity, digest) in self.files.items():
            _require(_file_identity(path) == identity, "frozen source identity changed: " + str(path))
            if strict:
                _require(sha256(path.read_bytes()).hexdigest() == digest, "frozen source bytes changed: " + str(path))
                _require(_file_identity(path) == identity, "source changed during strict audit: " + str(path))


@dataclass(frozen=True)
class FrameExpectation:
    base_sha256: str
    mask_sha256: str
    engine_steps: int
    packet_sha256: str | None = None

    def __post_init__(self):
        for value in (self.base_sha256, self.mask_sha256, self.packet_sha256):
            _require(value is None or isinstance(value, str) and len(value) == 64 and
                     all(c in "0123456789abcdef" for c in value), "invalid frame digest")
        _require(self.base_sha256 is not None and self.mask_sha256 is not None and
                 type(self.engine_steps) is int and self.engine_steps >= 0, "invalid frame expectation")


@dataclass(frozen=True)
class BoundHistoryCandidate:
    """Reducer projection bound to this frame, NOT source-authenticated evidence.

    Current PublicHistory.extra_groups declares external_producer_required.
    This input is receipt-only until a separately reviewed visibility producer
    exists. It cannot change any group from unknown to observed.
    """
    frame: FrameExpectation
    projection: Mapping

    def __post_init__(self):
        _require(isinstance(self.frame, FrameExpectation) and isinstance(self.projection, Mapping),
                 "history candidate needs frame binding and projection")
        object.__setattr__(self, "projection", _freeze(self.projection))


@dataclass(frozen=True)
class FrameSupplement:
    base: tuple[float, ...]
    mask: tuple[int, ...]
    extras: Mapping
    diagnostic_receipt: Mapping
    choice_metadata: Mapping | None = None  # immutable adapter input from this capture only

    @property
    def expectation(self):
        r = self.diagnostic_receipt
        return FrameExpectation(r["base_sha256"], r["mask_sha256"], r["engine_steps"], r["packet_sha256"])

    def decode(self):
        return decode_observation(self.base, obs_version=BASE_OBS_VERSION,
                                  upstream_commit=UPSTREAM_COMMIT, extras=self.extras)


def _assert_frame(expected, actual):
    _require(isinstance(expected, FrameExpectation), "explicit FrameExpectation required")
    _require((expected.base_sha256, expected.mask_sha256, expected.engine_steps) ==
             (actual.base_sha256, actual.mask_sha256, actual.engine_steps), "stale/wrong frame binding")
    if expected.packet_sha256 is not None:
        _require(expected.packet_sha256 == actual.packet_sha256, "same base but different probe metadata")


def _observed(value, kind, reference):
    return dict(availability="observed", value=value, evidence=dict(kind=kind, reference=reference))


def _unknown(reason):
    return dict(availability="unknown", reason=reason)


def _adapter_metadata_from_packet(packet, decoded):
    """Validate complete same-call adapter coordinates; never add them to S."""
    metadata = packet.get("adapter_metadata")
    _require(type(metadata) is dict and set(metadata) == {"schema", "in_battle", "game_count", "game_slots"},
             "missing/malformed complete adapter metadata")
    _require(metadata["schema"] == "silent-adapter-metadata-v1", "unexpected adapter metadata contract")
    battle = metadata["in_battle"]
    count = metadata["game_count"]
    slots = metadata["game_slots"]
    monsters = packet["counts"]["monsters"]
    _require(type(battle) is bool and battle == decoded.blocks["global"][0]["in_battle"] and
             type(packet["frame"]["in_battle"]) is bool and battle == packet["frame"]["in_battle"],
             "adapter battle flag differs from same frame")
    _require(type(monsters) is int and 0 <= monsters <= 5 and
             type(count) is int and 0 <= count <= 64 and type(slots) is list and len(slots) == count,
             "adapter list count/capacity/type mismatch")
    _require(all(type(slot) is int and -1 <= slot < monsters for slot in slots),
             "adapter list contains an invalid sim row")
    live_slots = [slot for slot in slots if slot >= 0]
    _require(len(set(live_slots)) == len(live_slots), "adapter list duplicates a sim row")
    _require(battle or (monsters == 0 and count == 0 and slots == []),
             "noncombat adapter list must be empty")
    return metadata


def _extras_from_packet(packet, decoded, reference):
    """Private deterministic conversion; capture() authenticates its only input."""
    spec = schema()
    raw = packet["counts"]
    blocks = decoded.blocks
    battle = blocks["global"][0]["in_battle"]
    counts = {k: raw[k] for k in ("relics", "deck", "hand", "draw", "discard", "exhaust", "monsters")}
    counts.update(nightmares=raw["nightmare_entries"], choices=raw["choice_slot_domain"],
                  potions=raw["potion_slots"], orbs=blocks["class"][0]["orb_slots"], known_positions=0)
    for key, limit in spec["capacity_limits"].items():
        _require(type(counts[key]) is int and 0 <= counts[key] <= limit, "actual count overflow/type: " + key)
    _require(len(packet["choices"]) == counts["choices"], "choice domain differs from actual probe rows")
    _require(len(packet["hand_visible"]) == counts["hand"] and len(packet["deck_visible"]) == counts["deck"],
             "visible container lengths disagree with actual counts")
    groups = {b["name"]: _unknown("public_visibility_or_history_not_verified") for b in spec["extra_blocks"]}
    groups["counts"] = _observed(counts, "actual_counts", reference + ":container_sizes_and_published_position_rows")
    for block in spec["extra_blocks"]:
        if block["scope"] == "combat" and not battle:
            groups[block["name"]] = dict(availability="not_applicable")
        if block["scope"] == "event" and (battle or blocks["global"][0]["screen"] != spec["enums"]["ScreenState"]["EVENT_SCREEN"]):
            groups[block["name"]] = dict(availability="not_applicable")
    if battle:
        for pile in ("hand", "draw", "discard", "exhaust", "nightmare"):
            count_key = "nightmares" if pile == "nightmare" else pile
            if counts[count_key] == 0:
                groups[pile + "_dynamics"] = _observed([], "actual_counts", reference + ":proved_empty:" + count_key)
        if counts["draw"] == 0:
            groups["known_positions"] = _observed([], "visible", reference + ":empty_draw_has_no_positions")
        else:
            groups["known_positions"] = _unknown("no_authenticated_history;zero_count_means_no_published_records_only")

    # Only this narrow starter-card rule is reviewed. In particular, "all
    # non-special cards" is unsafe: temporary-card exit writeback can affect a
    # newly appended Parasite slot. Diagnostic zero alone proves nothing.
    allowed = {spec["enums"]["CardId"][name] for name in _SAFE_ZERO_MISC}
    deck = packet["deck_visible"]
    if all(c["enum_id"] in allowed and type(c["misc"]) is int and c["misc"] == 0 for c in deck):
        groups["deck_misc"] = _observed([0] * counts["deck"], "static_rule", reference + ":starter_card_misc_zero_rule")
    else:
        groups["deck_misc"] = _unknown("deck_contains_unreviewed_or_dynamic_misc;raw_storage_not_public_proof")

    # A source ref is usable only where it addresses an existing public pile
    # row exactly. Hidden draw grid indices and ambiguous deck duplicates are
    # deliberately not reconstructed from internal storage.
    bindings = []
    failure = None
    offsets = {"bc.cards.hand": 1, "bc.cards.discardPile": 75, "bc.cards.exhaustPile": 139}
    for index, choice in enumerate(packet["choices"]):
        _require(choice["slot"] == index, "choice rows lost original slot order")
        row = blocks["choices"][index]
        _require(choice["kind"] == row["kind"], "choice kind differs from same base")
        source = choice["source_ref"]["container"]
        if choice["kind_name"] != "CARD":
            bindings.append(0)
        elif source in offsets:
            _require(choice["source_ref"]["public_slot"] == index, "public source slot mismatch")
            bindings.append(offsets[source] + index)
        elif source in ("displayed_card_offers", "displayed_reward_actions", "displayed_shop_slots", "displayed_task_options"):
            bindings.append(0)  # A static/current offer, not a reference to a pile instance.
        else:
            failure = "choice_reference_requires_additional_public_identity:" + source
            break
    groups["choice_bindings"] = _unknown(failure) if failure else _observed(bindings, "visible", reference + ":same_base_choice_sources")

    # Relic flags are inferable as false only when ALL four relevant relics are
    # absent in the complete base inventory. Presence needs visible/history proof.
    names = ("LIZARD_TAIL", "MAW_BANK", "NECRONOMICON", "HOVERING_KITE")
    ids = {r["id"] for r in blocks["relics"] if r["id"] is not None}
    if not ids.intersection(spec["enums"]["RelicId"][n] for n in names):
        fields = next(b["fields"] for b in spec["extra_blocks"] if b["name"] == "relic_flags")
        groups["relic_flags"] = _observed(dict.fromkeys(fields, False), "static_rule", reference + ":relevant_relics_absent")
    if "bottled_refs" in groups:
        bottles = ("BOTTLED_FLAME", "BOTTLED_LIGHTNING", "BOTTLED_TORNADO")
        if not ids.intersection(spec["enums"]["RelicId"][n] for n in bottles):
            fields = next(b["fields"] for b in spec["extra_blocks"] if b["name"] == "bottled_refs")
            _require(len(fields) == 3, "unexpected bottled reference schema")
            groups["bottled_refs"] = _observed(dict.fromkeys(fields, 0), "static_rule", reference + ":bottled_relics_absent")
        else:
            groups["bottled_refs"] = _unknown("bottled_relic_present_but_public_permanent_card_binding_not_verified")
    return dict(schema=EXTRA_SCHEMA_VERSION, base_sha256=base_observation_digest(decoded.base), groups=groups)


class SupplementProducer:
    """Own one frozen source binding; capture exclusively from the real probe.

    Default capture uses stat/alias identity checks. strict_audit=True rehashes
    all bound bytes before and after every capture and is not a speed baseline.
    The caller still owns reset/run identity; equal states do not prove same run.
    """
    def __init__(self, *, strict_audit=False):
        _require(type(strict_audit) is bool, "strict_audit must be a boolean")
        self.strict_audit = strict_audit
        _require(sha256((ROOT / "contracts/state_schema.json").read_bytes()).hexdigest() == SCHEMA_SHA256,
                 "decoder cached schema differs from current schema; fresh process required")
        _require(sha256(Path(__file__).read_bytes()).hexdigest() == _IMPORTED_SOURCE_SHA256,
                 "producer source changed after import; fresh process required")
        receipt_path = ROOT / "contracts/backend_build.json"
        receipt_bytes = receipt_path.read_bytes()
        self.receipt = json.loads(receipt_bytes)
        # Import only fixed paths from the build receipt; no caller-provided module.
        for name, entry in (("sts_env", self.receipt["module"]),
                            ("sts_public_probe", self.receipt["auxiliary_modules"]["sts_public_probe"])):
            spec = find_spec(name)
            expected_path = (ROOT / entry["path"]).resolve()
            _require(spec is not None and isinstance(spec.loader, ExtensionFileLoader) and
                     Path(spec.origin).resolve() == expected_path,
                     "unreviewed module would be imported: " + name)
            _require(sha256(expected_path.read_bytes()).hexdigest() == entry["sha256"],
                     "module hash mismatch before import: " + name)
        self.backend = import_module("sts_env")
        self.probe = import_module("sts_public_probe")
        for name, module, entry in (("sts_env", self.backend, self.receipt["module"]),
                                    ("sts_public_probe", self.probe, self.receipt["auxiliary_modules"]["sts_public_probe"])):
            _require(isinstance(module, ModuleType) and sys.modules.get(name) is module and
                     isinstance(module.__spec__.loader, ExtensionFileLoader), "real extension module required: " + name)
            expected = (ROOT / entry["path"]).resolve()
            _require(Path(module.__file__).resolve() == expected and Path(module.__spec__.origin).resolve() == expected,
                     "wrong loaded module path: " + name)
            _require(sha256(expected.read_bytes()).hexdigest() == entry["sha256"], "loaded module hash mismatch: " + name)
        verified = verify_backend_build(self.backend)
        _require(verified == self.receipt and receipt_path.read_bytes() == receipt_bytes, "build receipt changed during verification")
        self._inspect = self.probe.inspect_env
        self._env_type = self.backend.Env
        _require(inspect.isbuiltin(self._inspect) and self._inspect.__module__ == "sts_public_probe", "probe function was replaced")
        sources = json.loads((ROOT / "contracts/SOURCES.json").read_text())
        paths = [ROOT / p for p in self.receipt["source_files_sha256"]]
        paths += [receipt_path, ROOT / self.receipt["module"]["path"], ROOT / "contracts/SOURCES.json",
                  ROOT / sources["upstream"]["local_overlays"][0]["file"], Path(__file__),
                  Path(__file__).with_name("observation.py"), Path(__file__).with_name("build_identity.py"),
                  ROOT / "contracts/state_schema.json"]
        paths += [ROOT / m["path"] for m in self.receipt["auxiliary_modules"].values()]
        self._files = _FileFreeze(paths)
        # Close the interval between receipt verification and freezing identities.
        _require(verify_backend_build(self.backend) == self.receipt and receipt_path.read_bytes() == receipt_bytes,
                 "build sources changed while producer binding was established")
        self._files.check(strict=True)
        self._build_sha = sha256(receipt_bytes).hexdigest()

    def _check(self):
        _require(sys.modules.get("sts_env") is self.backend and sys.modules.get("sts_public_probe") is self.probe and
                 self.probe.inspect_env is self._inspect and self.backend.Env is self._env_type,
                 "loaded producer modules/functions were replaced")
        self._files.check(self.strict_audit)

    def capture(self, env, *, expected=None, history=None):
        self._check()
        _require(type(env) is self._env_type, "only the bound real Env is accepted")
        packet = self._inspect(env)  # The sole acquisition; never accept a caller's packet.
        _require(packet["schema"] == "silent-public-probe-v2" and packet["backend_observation_version"] == BASE_OBS_VERSION,
                 "unexpected probe contract")
        decoded = decode_observation(packet["base1761"], obs_version=BASE_OBS_VERSION, upstream_commit=UPSTREAM_COMMIT)
        adapter_metadata = _adapter_metadata_from_packet(packet, decoded)
        mask = tuple(int(x) for x in packet["mask146"])
        _require(len(mask) == 146 and all(x in (0, 1) for x in mask), "invalid same-call mask")
        current = FrameExpectation(base_observation_digest(decoded.base), _digest(mask), packet["frame"]["engine_steps"], _digest(packet))
        if expected is not None:
            _assert_frame(expected, current)
        if history is not None:
            _require(isinstance(history, BoundHistoryCandidate), "hand-written history groups are not a public producer")
            _assert_frame(history.frame, current)
        extras = _extras_from_packet(packet, decoded, "probe:" + current.packet_sha256)
        state = decode_observation(decoded.base, obs_version=BASE_OBS_VERSION, upstream_commit=UPSTREAM_COMMIT, extras=extras)
        _require(len(state.vector) == OBSERVATION_DIMENSION and not state.training_eligible, "unexpected decoded state/admission")
        self._check()
        _require(env.steps == current.engine_steps, "Env advanced while supplement was being produced")
        receipt = dict(schema=PRODUCER_SCHEMA, base_sha256=current.base_sha256, mask_sha256=current.mask_sha256,
            packet_sha256=current.packet_sha256, engine_steps=current.engine_steps, build_receipt_sha256=self._build_sha,
            source_check_mode="full_hash_each_capture" if self.strict_audit else "initial_full_hash_then_file_identity_each_capture",
            known_positions_count_semantics="published_verified_rows_only;zero_with_unknown_does_not_assert_no_known_order",
            choices_count_semantics="original_slot_domain_not_described_or_legal_count",
            adapter_metadata=adapter_metadata, adapter_metadata_sha256=_digest(adapter_metadata),
            adapter_metadata_scope="adapter_only_not_state_or_policy_input",
            history_candidate_sha256=None if history is None else _digest(history.projection),
            history_source_authenticated=False, source_observed_is_native_validated=False, training_eligible=False)
        choice_metadata = _freeze({
            "choices": packet["choices"],
            "selection": packet["selection"],
            "packet_sha256": current.packet_sha256,
        })
        return FrameSupplement(decoded.base, mask, _freeze(extras), _freeze(receipt), choice_metadata)
