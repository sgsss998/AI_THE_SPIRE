"""Explicit audit entry point for the isolated hand-order ABI and v2 compact view."""
from dataclasses import dataclass, replace
from hashlib import sha256
from importlib import import_module
from importlib.machinery import ExtensionFileLoader
from importlib.util import find_spec
import json
from numbers import Integral
from pathlib import Path
import sys
from threading import RLock
from types import SimpleNamespace
from uuid import uuid4

from silent_env.actions import IllegalGameAction
from silent_env.canonical_choices import ActionBinding, dynamic_bindings
from silent_env.canonical_runtime import CanonicalAuditSession, _fixed_action_to_sim
from silent_env.observation import BASE_OBS_VERSION, UPSTREAM_COMMIT, decode_observation
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from silent_env.supplement_producer import _adapter_metadata_from_packet, _digest, _extras_from_packet, _freeze
from .projection import HandOrder, project

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINNED_BUILD = HERE/'build/59283701-22d9-4b6c-a24d-dbb5b115cd55/BUILD.json'
PINNED_SHA = '5f81347346994e460ceaa8e500ff3f08637a33f2eb4a220cff467fc8f6105fa5'
INTERFACE = 'silent-hand-order-v2-policy-audit-v1'
_IMPORT_LOCK = RLock()

def _verify(path, expected):
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise RuntimeError(f'Candidate source or module differs: {path}')

def _load(receipt_path, receipt_hash):
    with _IMPORT_LOCK:
        path = Path(receipt_path).resolve()
        _verify(path,receipt_hash)
        receipt = json.loads(path.read_bytes())
        if (receipt['schema'] != 'isolated-hand-pybind-v1' or receipt['training_eligible'] is not False
                or receipt['stable_receipt_sha256'] != '72f37a119778b61415427da6000ac1ac4cb14d9f8553b47411718c9c00f3435c'):
            raise RuntimeError('Wrong candidate ABI/kernel receipt')
        for source, expected in receipt['sources'].items():
            _verify(ROOT/source,expected)
        names = ('sts_env','sts_public_probe','_fixture_setup')
        if set(receipt['modules']) != set(names):
            raise RuntimeError('Incomplete candidate build')
        for name in names:
            info = receipt['modules'][name]
            expected = path.parent/info['file']
            _verify(expected,info['sha256'])
            loaded = sys.modules.get(name)
            if loaded is not None and Path(loaded.__file__).resolve() != expected:
                raise RuntimeError('Different pybind ABI already loaded; start a fresh process')
        sys.path.insert(0,str(path.parent))
        try:
            for name in names:
                spec = find_spec(name)
                if (spec is None or not isinstance(spec.loader, ExtensionFileLoader)
                        or Path(spec.origin).resolve() != path.parent/receipt['modules'][name]['file']):
                    raise RuntimeError(f'Could not locate isolated extension {name}')
            modules = tuple(import_module(name) for name in names)
        finally:
            sys.path.remove(str(path.parent))
        if (modules[0].OBS_SIZE,modules[0].N_ACTIONS,modules[0].OBS_VERSION) != (1761,146,4):
            raise RuntimeError('Candidate changed upstream dimensions')
        return modules


def _decode(base, extras=None):
    return decode_observation(base,obs_version=BASE_OBS_VERSION,upstream_commit=UPSTREAM_COMMIT,extras=extras)


@dataclass(frozen=True)
class CandidateFrame:
    frame_id: str
    state: object
    storage_state: object
    raw_base: tuple
    backend_mask: tuple
    hand_order: HandOrder
    bindings: tuple[ActionBinding,...]
    gaps: tuple
    done: bool
    engine_steps: int
    packet_sha256: str
    choice_metadata: object
    interface: str = INTERFACE
    training_eligible: bool = False

    @property
    def observed_policy_ids(self):
        return tuple(binding.policy_id for binding in self.bindings)


def _bindings(packet, storage_state, order, mask, token, digest):
    meta = dict(choices=packet['choices'],selection=packet['selection'],packet_sha256=digest)
    raw = SimpleNamespace(state=storage_state,backend_mask=mask,frame_id=token,
        done=packet['frame']['done'],supplement=SimpleNamespace(
            choice_metadata=meta,expectation=SimpleNamespace(packet_sha256=digest)))
    dynamic,gaps = dynamic_bindings(raw)
    if order.active:
        mapped = []
        for binding in dynamic:
            if binding.operation in ('select_hand_card','unselect_hand_card'):
                slot = binding.simulator_id-81
                undo = binding.operation == 'unselect_hand_card'
                visible = order.selected if undo else order.remaining
                binding = replace(binding,policy_id=(179 if undo else 110)+visible.index(slot),
                                  choice_row=order.all.index(slot))
            mapped.append(binding)
        dynamic = mapped
    fixed = CanonicalAuditSession._canonical_context_from_frame(raw)
    for policy in (*range(60),*range(70,100),*range(105,110),170):
        try:
            sim = _fixed_action_to_sim(policy,fixed)
        except IllegalGameAction:
            continue
        if policy < 60 and order.active:
            raise ValueError('Unexpected ordinary play during modal HAND selection')
        dynamic.append(ActionBinding(policy,sim,'fixed'))
    by_policy = {b.policy_id for b in dynamic}
    by_sim = {b.simulator_id for b in dynamic}
    if len(dynamic) != len(by_policy) or len(dynamic) != len(by_sim):
        raise ValueError('Candidate binding collision')
    uncovered = [i for i,v in enumerate(mask) if v and i not in by_sim]
    if uncovered:
        gaps += ('unmapped_simulator_ids:'+','.join(map(str,uncovered)),)
    return tuple(sorted(dynamic,key=lambda b:b.policy_id)), tuple(gaps)


class CandidateSession:
    """One Silent Env per session. Dispatch uses a token bound to the last actual capture."""
    def __init__(self, *, receipt=PINNED_BUILD, receipt_sha256=PINNED_SHA):
        self._backend,self._probe,self._setup = _load(receipt,receipt_sha256)
        self._lock = RLock()
        self._env = self._current = None

    def reset(self, seed, *, ascension=20, final_act=True):
        with self._lock:
            self._current = None
            self._env = self._backend.Env()
            self._env.reset(seed,ascension,final_act,'SILENT')
            return self._capture()

    def reset_fixture(self, request):
        """Audit-only scenario with real Env::step after the explicit setup."""
        with self._lock:
            self._current = None
            if request.get('op') != 'reset_fixture':
                raise ValueError('Explicit reset_fixture required')
            self._env = self._setup.make_env(json.dumps(request))
            return self._capture()

    def _capture(self):
        packet = self._probe.inspect_env(self._env)
        if packet['schema'] != 'silent-public-probe-v2' or packet['training_eligible'] is not False:
            raise ValueError('Wrong candidate probe')
        raw = _decode(packet['base1761'])
        _adapter_metadata_from_packet(packet,raw)
        digest = _digest(packet)
        extras = _extras_from_packet(packet,raw,'isolated-hand-probe:'+digest)
        storage = _decode(raw.base,extras)
        order = HandOrder.from_packet(packet)
        base, projected = project(raw.base, extras, order)
        state = _decode(base,projected) if order.active else storage
        mask = tuple(map(int,packet['mask146']))
        steps = packet['frame']['engine_steps']
        if (len(mask)!=146 or set(mask)-{0,1} or steps!=self._env.steps
                or len(state.vector)!=3118 or state.training_eligible):
            raise ValueError('Invalid candidate capture')
        token = str(uuid4())
        bindings,gaps = _bindings(packet,storage,order,mask,token,digest)
        choice_metadata = _freeze(dict(choices=packet['choices'],selection=packet['selection'],packet_sha256=digest))
        self._current = CandidateFrame(token,state,storage,raw.base,mask,order,bindings,gaps,
                                       packet['frame']['done'],steps,digest,choice_metadata)
        return self._current

    def step(self, policy_id, *, frame_id):
        with self._lock:
            frame = self._current
            if (frame is None or type(frame_id) is not str or frame.frame_id != frame_id
                    or self._env.steps != frame.engine_steps):
                raise StaleFrameError('An unused current candidate frame is required')
            if isinstance(policy_id,bool) or not isinstance(policy_id,Integral):
                raise ValueError('Expected integer A189 decision')
            binding = next((b for b in frame.bindings if b.policy_id == policy_id),None)
            if binding is None or not self._env.is_valid(binding.simulator_id):
                raise UnverifiedSemanticsError('No verified same-frame action at this position')
            self._current = None
            if not self._env.step(binding.simulator_id) or self._env.steps != frame.engine_steps+1:
                raise RuntimeError('Engine refused or consumed an unexpected number of steps')
            return self._capture()
