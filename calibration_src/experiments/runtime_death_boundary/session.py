"""Candidate phase contract. The signed base S remains unchanged. The wrapper has its own state version."""
from dataclasses import dataclass, replace
from functools import lru_cache
from numbers import Integral
import json
import sys
from pathlib import Path
from threading import RLock
from uuid import uuid4

from experiments.action193_grid import CompactPolicySession
from experiments.defeated_slime_public.verify import START, WIDTH, WEAK
from experiments.policy_event_integration.session import load_extension
from experiments.public_hand_fees.session import SUFFIX
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION, NATIVE_VERSION
from silent_env.native_compare import verify_capture_record
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

HERE=Path(__file__).resolve().parent
BUILD=HERE/'build/586e3017-4c5e-419d-86ff-971b232a66f4/BUILD.json'
PIN='c5d102e93d5ae6efb6af131076a51209953f46d1be3e9772fd2a524ff5587005'
NO=(False,)*ACTION_COUNT
IDS=schema()['enums']['MonsterId']
PAIR=(IDS['ACID_SLIME_S']+1,IDS['SPIKE_SLIME_M']+1)
ORDINARY='ordinary'
WAIT='waiting_for_dead_slime'
CLEAR='settled_dead_slime'
UNKNOWN='death_boundary_unknown'


@lru_cache(maxsize=1)
def observer():
    return load_extension(BUILD,PIN)


class SettledSession:
    """Actual model reset/step. No archive, episode index, time, future action, or native lookups."""
    def __init__(self,delegate=None,backing=None):
        self._parent=CompactPolicySession() if delegate is None and backing is None else delegate if delegate is not None else backing
        self._backing=self._parent if backing is None else backing
        if not isinstance(self._backing,CompactPolicySession):
            raise ValueError('An explicit owned A193 backing is required for a decorated delegate')
        self._links=[]
        node=self._parent
        while node is not self._backing:
            fields=vars(node)
            if any(owner is node for owner,_ in self._links):
                raise ValueError('Cycle in A193 delegate')
            if 'delegate' in fields and '_bound' in fields:
                self._links.append((node,'bound'))
                node=fields['delegate']
            elif '_owner' in fields:
                self._links.append((node,'owner'))
                node=fields['_owner']
            else:
                raise ValueError('Supplied backing is not the delegate’s owned A193 instance')
        self._lock=RLock()
        self._current=self._source=None
        self.phase=None

    def _publish(self,f):
        src=self._backing._source
        base=self._backing._current
        if f is not self._parent._current or base is None or any(
                how=='bound' and node._bound is not node.delegate._current for node,how in self._links):
            raise StaleFrameError('Delegated views do not refer to the same A193 state')
        raw=src._current
        v=f.state.vector
        phase=ORDINARY
        if not f.done and v[7] and any(v[START+i*WIDTH+4] or v[START+i*WIDTH+5] for i in range(5)):
            phase=UNKNOWN
            if (f.page=='DELEGATED' and not f.done and raw is not None and raw is self._backing._raw
                    and base.page==f.page and base.state.vector==v and base.engine_steps==f.engine_steps
                    and raw.engine_steps==f.engine_steps and raw.raw_base[START:START+2*WIDTH]==v[START:START+2*WIDTH]
                    and (v[START],v[START+WIDTH])==PAIR and v[WEAK]==1 and not any(v[START+WIDTH*j] for j in range(2,5))
                    and not any(f.supported_actions[a] for a in (*range(10,20),*range(75,80)))
                    and observer().allows_projection(src._env,f.engine_steps)):
                phase=CLEAR
                v=(*v[:WEAK],0,*v[WEAK+1:])
        version=f.state.state_version.removesuffix(SUFFIX)+'+settled-ordinary-acid-slime-v1'+SUFFIX
        result=replace(f,frame_id=str(uuid4()),state=replace(f.state,vector=v,state_version=version))
        if phase==UNKNOWN:
            result=replace(result,policy_mask=None,supported_actions=NO,action_gaps=(*result.action_gaps,UNKNOWN))
        self.phase,self._source,self._current=phase,f,result
        return result

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            self._current=None
            return self._publish(self._parent.reset(seed,ascension=ascension,final_act=final_act))

    def reset_fixture(self,request):
        with self._lock:
            self._current=None
            return self._publish(self._parent.reset_fixture(request))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            if self._current is None or self._current.frame_id!=frame_id or self._source is not self._parent._current:
                raise StaleFrameError('Expected current unsettled/settled policy frame')
            if (action_version!=POLICY_VERSION or self.phase==UNKNOWN or isinstance(action_id,bool)
                    or not isinstance(action_id,Integral) or not 0<=action_id<ACTION_COUNT
                    or not self._current.supported_actions[action_id]):
                raise UnverifiedSemanticsError('Unreviewed action version or death boundary')
            self._current=None
            return self._publish(self._parent.step(action_id,frame_id=self._source.frame_id,action_version=action_version))


def native_phase(n):
    """On this narrow domain an explicit WAIT precedes CLEAR. Legacy diagnostics alone cannot authorize dispatch."""
    if n.get('screen')=='GAME_OVER' and n.get('terminal_or_room_complete') is True:
        return ORDINARY
    phase=n.get('room_phase')
    if not isinstance(phase,str):
        return UNKNOWN
    if phase!='COMBAT':
        return ORDINARY
    ms=n.get('monsters')
    if (not isinstance(ms,list) or not ms or not all(isinstance(m,dict) and type(m.get('hp')) is int
            and all(type(m.get(k)) is bool for k in ('is_dead','is_dying','half_dead','escaped','is_escaping'))
            for m in ms)):
        return UNKNOWN
    if not any(m.get('hp',0)<=0 or any(m.get(k) for k in ('is_dead','is_dying','half_dead','escaped','is_escaping')) for m in ms):
        return ORDINARY
    try:
        if (len(ms)!=2 or [m['id'] for m in ms]!=['AcidSlime_S','SpikeSlime_M']
                or ms[0]['class']!='com.megacrit.cardcrawl.monsters.exordium.AcidSlime_S'
                or ms[1]['class']!='com.megacrit.cardcrawl.monsters.exordium.SpikeSlime_M'
                or any(ms[0][k] for k in ('escaped','is_escaping','half_dead','intent_visible'))
                or ms[0]['is_dying'] is not True or ms[0]['hp']!=0 or ms[1]['hp']<=0
                or any(ms[1][k] for k in ('is_dead','is_dying','escaped','is_escaping','half_dead'))
                or n['screen']!='NONE' or n['screen_up'] or not n['stable_combat'] or not n['stable_decision']):
            return UNKNOWN
        powers=[(p['id'],p['amount']) for p in ms[0]['powers']]
        if ms[0]['is_dead'] is False and powers==[('Weakened',1)]:
            return WAIT
        boundary=n['decision_boundary']
        q=boundary['diagnostics']
        if (ms[0]['is_dead'] is True and not powers and boundary['kind']=='COMBAT_WAIT' and boundary['admissible']
                and boundary['history_safe'] and not boundary['reasons'] and q['phase']=='WAITING_ON_USER'
                and not any(q[k] for k in ('action_queue_size','pre_turn_queue_size','card_queue_size','monster_queue_size',
                                           'using_card','end_turn_queued','turn_has_ended','input_pending','popup_open'))):
            return CLEAR
    except (KeyError,TypeError):
        return UNKNOWN
    return UNKNOWN


@dataclass(frozen=True)
class NativeFrame:
    session:str
    sequence:int
    raw_sha256:str
    phase:str
    done:bool=False


class NativeGate:
    """Bind an existing native transport to independent bracketed captures from this process.

    Call observe() again after WAIT/UNKNOWN. It requests one observation with no gameplay action.
    step() always submits using the exact admitted Snapshot as the transport precondition.
    """
    def __init__(self,transport,read_capture,refresh_has_no_game_input):
        self.transport=transport
        self.read_capture=read_capture
        self.refresh_has_no_game_input=refresh_has_no_game_input
        self.current=self._snapshot=self._last=self._last_snapshot=self._witness=None
        self._lock=RLock()

    @classmethod
    def from_logs(cls,transport,native_log):
        """Use the existing native A193 transport with the active native and CM journal pair."""
        if getattr(sys.modules.get(type(transport).__module__),'ACTION_CONTRACT_VERSION',None)!=NATIVE_VERSION:
            raise UnverifiedSemanticsError('An explicit native A193 transport is required')
        path=Path(native_log)
        def one(path,key,value):
            with path.open('rb') as stream:
                for line in stream:
                    if not line.endswith(b'\n'):
                        break
                    row=json.loads(line)
                    if row.get(key)==value:
                        return row
            raise StaleFrameError('Native/bridge capture not yet complete')
        def read(snapshot):
            meta=snapshot.raw['capture_alignment']
            if path.parent.name!=meta['native_session']:
                raise StaleFrameError('Native process changed')
            scope=dict(native_session=meta['native_session'],native_after_sequence=0,
                       native_through_sequence=meta['native_record_sequence'],
                       bridge_session=snapshot.session,bridge_sequence=snapshot.sequence)
            return (one(path,'seq',meta['native_record_sequence']),
                    one(transport.session_dir/'raw.jsonl','sequence',snapshot.sequence),scope)
        def no_game_input(before,after):
            # The only controller permitted during a hold is the read-only state query.
            rawfile=transport.session_dir/'raw.jsonl'
            lo=one(rawfile,'sequence',before.sequence)
            hi=one(rawfile,'sequence',after.sequence)
            if not (lo['raw_hash']==before.raw_hash and hi['raw_hash']==after.raw_hash
                    and before.session==lo['session']==hi['session']==after.session):
                return False
            low=before.raw['capture_alignment']
            high=after.raw['capture_alignment']
            if low['native_session']!=high['native_session'] or low['native_record_sequence']>=high['native_record_sequence']:
                return False
            with path.open('rb') as stream:
                for line in stream:
                    if not line.endswith(b'\n'):
                        return False
                    event=json.loads(line)
                    if event['seq']>high['native_record_sequence']:
                        break
                    if low['native_record_sequence']<event['seq'] and event['kind'] not in ('native_state','native_capture'):
                        return False
            with (transport.session_dir/'attempts.jsonl').open('rb') as stream:
                for line in stream:
                    if not line.endswith(b'\n'):
                        return False
                    row=json.loads(line)
                    if not lo['received_monotonic']<row['monotonic']<=hi['received_monotonic']:
                        continue
                    if row['event']=='request_received' and row.get('request',{}).get('kind')!='query':
                        return False
                    if row['event'] in ('dispatch_intent','dispatched') and row.get('command')!='state':
                        return False
            return True
        return cls(transport,read,no_game_input)

    def observe(self):
        with self._lock:
            prior=self._last
            self.current=self._snapshot=None
            if prior is not None and prior.phase in (WAIT,UNKNOWN):
                reply=self.transport.query_state()
                if reply.status!='query_observation':
                    raise UnverifiedSemanticsError('Fresh observation query failed')
            snapshot=self.transport.read_current()
            if prior is not None and prior.phase in (WAIT,UNKNOWN) and (
                    snapshot.session!=prior.session or snapshot.sequence<=prior.sequence):
                raise StaleFrameError('Fresh native capture required after wait')
            if prior is not None and prior.phase in (WAIT,UNKNOWN):
                if (reply.after is None or reply.after.raw_hash!=snapshot.raw_hash or reply.after.sequence!=snapshot.sequence
                        or not self.refresh_has_no_game_input(self._last_snapshot,snapshot)):
                    self._witness=None
                    raise StaleFrameError('Unverified observation query or gameplay during wait')
            record,bridge,scope=self.read_capture(snapshot)
            cap=verify_capture_record(record,bridge_row=bridge,scope=scope)
            if (cap.evidence['bridge_sequence']!=snapshot.sequence or cap.evidence['bridge_session']!=snapshot.session
                    or cap.evidence['bridge_raw_sha256']!=snapshot.raw_hash or snapshot.raw!=bridge['raw']):
                raise StaleFrameError('Different native observation and bridge frame')
            n=cap.payload
            phase=native_phase(n)
            terminal=(n.get('screen')=='GAME_OVER' and n.get('terminal_or_room_complete') is True)
            mark=None
            if phase in (WAIT,CLEAR):
                mark=(snapshot.session,n.get('act'),n.get('floor'),
                      tuple((m.get('id'),m.get('max_hp')) for m in n['monsters']))
            if phase in (WAIT,CLEAR):
                cm=((snapshot.raw.get('game_state') or {}).get('combat_state') or {}).get('monsters') or []
                needed=[('Weakened',1)] if phase==WAIT else []
                if (len(cm)!=2 or [m.get('id') for m in cm]!=['AcidSlime_S','SpikeSlime_M']
                        or cm[0].get('current_hp')!=0 or cm[0].get('is_gone') is not True or cm[0].get('half_dead') is not False
                        or not isinstance(cm[0].get('powers'),list)
                        or [(p.get('id'),p.get('amount')) for p in cm[0]['powers']]!=needed):
                    phase=UNKNOWN
            if prior is not None and prior.phase==WAIT and not terminal and (mark!=self._witness or phase not in (WAIT,CLEAR)):
                phase=UNKNOWN
            if phase==WAIT:
                self._witness=mark
            elif phase==CLEAR and self._witness!=mark:
                phase=UNKNOWN  # Fully cleared with no history cannot identify the former power.
            elif phase not in (CLEAR,WAIT):
                self._witness=None
            self._snapshot=self._last_snapshot=snapshot
            self.current=self._last=NativeFrame(snapshot.session,snapshot.sequence,snapshot.raw_hash,phase,terminal)
            return self.current

    def step(self,action_id,*,frame,action_version):
        with self._lock:
            if self.current is None or frame is not self.current:
                raise StaleFrameError('Expected exact issued capture')
            if action_version!=NATIVE_VERSION:
                raise UnverifiedSemanticsError('Expected native A193 coordinates')
            if frame.done or frame.phase not in (ORDINARY,CLEAR):
                raise UnverifiedSemanticsError('Wait for a fresh admitted native decision')
            snapshot=self._snapshot
            self.current=self._snapshot=None
            return self.transport.step(action_id,expected_snapshot=snapshot)
