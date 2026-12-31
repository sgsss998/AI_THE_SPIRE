"""One real Env and one capture per decision for HAND and four public A20 events."""
from dataclasses import replace
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from threading import RLock

from experiments.hand_binding_v3.model_env import PolicySession, _model_frame
from experiments.policy_backend_hand_order.candidate import CandidateSession, PINNED_SHA, ROOT, _decode
from experiments.public_event_values.projection import EventProjection, FIELDS, IDS, PAGES
from silent_env.interface import InterfaceMismatch
from silent_env.observation import EXTRA_SCHEMA_VERSION, base_observation_digest

from .build import digest

HERE = Path(__file__).resolve().parent
MANIFEST = HERE/"build/9596188e-c696-41bb-afb5-36dfe2d7fa2f/BUILD.json"
MANIFEST_SHA = "12d060739221cfd5c56094f1a0a3072196051de7371bc433fccd3b02c18d0586"


def load_extension(manifest, expected):
    if digest(manifest) != expected:
        raise InterfaceMismatch("Wrong isolated event probe receipt")
    receipt = json.loads(manifest.read_bytes())
    path = manifest.parent/receipt["file"]
    if (receipt["parent_sha256"] != PINNED_SHA or digest(path) != receipt["sha256"]
            or any(digest(ROOT/rel)!=expected for rel,expected in receipt["sources"].items())):
        raise InterfaceMismatch("Event observer and HAND ABI differ from the paired builds")
    spec = spec_from_file_location(receipt["name"],path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def with_offer(source):
    meta = source.choice_metadata
    if meta["packet_sha256"] != source.packet_sha256:
        raise InterfaceMismatch("Event offers must come from this same-frame packet")
    offer = meta["selection"].get("reviewed_public_event")
    if offer is None:
        return source
    state = source.storage_state
    glob = state.blocks["global"][0]
    event_id = offer["event_id"]
    if (type(event_id) is not int or event_id != glob["event"] or event_id not in IDS.values()
            or glob["ascension"] != 20 or glob["in_battle"] or type(offer["phase"]) is not int
            or offer["phase"] != 0 or source.hand_order.active):
        raise InterfaceMismatch("Unexpected event ID, phase or HAND state")
    name = next(k for k,v in IDS.items() if v==event_id)
    rows = [dict(row) for row in offer["options"]]
    slots = tuple(offer["choice_slots"])
    ctx = {b.choice_row:b for b in source.bindings if b.operation=="choose_event_option"}
    if (len(rows) != len(PAGES[name]) or any(set(row) - set(FIELDS) for row in rows)
            or any(type(i) is not int for i in slots)
            or slots != tuple(i for i in range(len(rows)) if source.backend_mask[81+i])
            or set(slots)!=ctx.keys() or any(row and i not in slots for i,row in enumerate(rows))):
        raise InterfaceMismatch("Typed offer, physical option rows or backend mask disagree")
    for dense, physical in enumerate(slots):
        terms = set(PAGES[name][physical][2])
        if name=="The Cleric" and physical==1:
            terms.add("card_count")
        if set(rows[physical]) != terms or any(type(v) is not int for v in rows[physical].values()):
            raise InterfaceMismatch("Expected the complete reviewed terms for each enabled button")
        b = ctx[physical]
        r = meta["choices"][physical]
        if (b.simulator_id!=81+physical or b.policy_id!=110+dense or r["slot"]!=physical
                or r["kind_name"]!="EVENT_OPTION" or r["source_ref"]["public_slot"]!=physical):
            raise InterfaceMismatch("Public event command addresses a different option")
    bindings = source.bindings
    gaps = source.gaps
    # The native Cleric locks heal below 35. The frozen C++ kernel allows it.
    # Retain the true raw mask as evidence; only expose the actually clickable Leave.
    if name=="The Cleric" and glob["gold"]<35:
        if slots != (0,2):
            raise InterfaceMismatch("Unexpected low-gold Cleric kernel shape")
        slots = (2,)
        rows[0] = {}
        bindings = tuple(replace(ctx[2],policy_id=110) if b==ctx[2] else b for b in bindings if b!=ctx[0])
        # Both base choices[0] and mask146 still claim the slot is legal.
        gaps += ("kernel_cleric_heal_enabled_below_35_native_floor",)
    if state.extra_groups["event_values"]["availability"]!="unknown":
        raise InterfaceMismatch("Conflicting event producer")
    groups = dict(state.extra_groups)
    groups["event_values"] = dict(availability="observed",
        value=EventProjection(name,0,rows,list(slots)).value(),
        evidence=dict(kind="visible",reference="same-capture-event-offer:"+source.packet_sha256))
    updated = _decode(source.raw_base,dict(schema=EXTRA_SCHEMA_VERSION,
                                           base_sha256=base_observation_digest(source.raw_base),groups=groups))
    return replace(source,storage_state=updated,state=updated,bindings=bindings,gaps=gaps)


class _EventSource(CandidateSession):
    def __init__(self):
        super().__init__()
        self._probe = load_extension(MANIFEST,MANIFEST_SHA)

    def _capture(self):
        raw = super()._capture()
        self._current = None
        self._current = with_offer(raw)
        return self._current


class EventPolicySession(PolicySession):
    """Normal Silent reset/step entry with the reviewed public event producer also installed."""
    def __init__(self):
        self._session = _EventSource()
        self._current = None
        self._lock = RLock()

    @staticmethod
    def project_captured(source):
        return _model_frame(source)
