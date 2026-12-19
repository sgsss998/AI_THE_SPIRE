"""Two-opponent ordinary deaths, identified by source order, native type and both capture channels."""
from experiments.runtime_death_boundary import session as old
from silent_env.native_compare import verify_capture_record

NORMAL='FuzzyLouseNormal'
DEFENSIVE='FuzzyLouseDefensive'
SMALL='SpikeSlime_S'
MEDIUM='AcidSlime_M'
TYPES={NORMAL:'LouseNormal',DEFENSIVE:'LouseDefensive',SMALL:'SpikeSlime_S',MEDIUM:'AcidSlime_M'}
FALSE=('escaped','is_escaping','half_dead')
QUEUES=('action_queue_size','pre_turn_queue_size','card_queue_size','monster_queue_size',
        'using_card','end_turn_queued','turn_has_ended','input_pending','popup_open')


def sources(n):
    ms=n.get('monsters')
    if not isinstance(ms,list) or len(ms)!=2:return False
    ids=[m.get('id') for m in ms]
    return all(x in (NORMAL,DEFENSIVE) for x in ids) or ids==[SMALL,MEDIUM]


def keys(powers):
    return sorted((p['id'],p['amount']) for p in powers)


def phase(n,cm):
    if not sources(n) or n.get('room_phase')!='COMBAT' or n.get('screen')!='NONE':return old.UNKNOWN,None
    try:
        ms=n['monsters'];g=cm['game_state'];visible=g['combat_state']['monsters']
        if len(visible)!=2 or n['screen_up'] or not n['stable_combat'] or not n['stable_decision']:return old.UNKNOWN,None
        for m,v in zip(ms,visible):
            if (m['class']!='com.megacrit.cardcrawl.monsters.exordium.'+TYPES[m['id']]
                or any(type(m[k]) is not bool for k in (*FALSE,'is_dead','is_dying','intent_visible'))
                or any(m[k] is not False for k in FALSE) or v['half_dead'] is not False
                or (m['id'],m['max_hp'],m['hp'],m['block'],keys(m['powers']))!=(v['id'],v['max_hp'],v['current_hp'],v['block'],keys(v['powers']))):
                return old.UNKNOWN,None
        pending=[j for j,m in enumerate(ms) if m['hp']<=0 or m['is_dying'] or m['is_dead']]
        if not pending:return old.ORDINARY,None
        if len(pending)!=1:return old.UNKNOWN,None
        slot,=pending;m=ms[slot];other=ms[1-slot]
        if m['id'] not in (NORMAL,DEFENSIVE,SMALL) or (m['hp'],m['is_dying'],m['intent_visible'])!=(0,True,False):return old.UNKNOWN,None
        if visible[slot]['is_gone'] is not True or visible[1-slot]['is_gone'] is not False or other['hp']<=0:return old.UNKNOWN,None
        identity=(n['act'],n['floor'],tuple((x['id'],x['max_hp']) for x in ms),slot)
        if m['powers']:return old.UNKNOWN,None
        if m['is_dead'] is False:return old.WAIT,identity
        d=n['decision_boundary'];diag=d['diagnostics']
        if (m['is_dead'] is not True or m['powers'] or d['kind']!='COMBAT_WAIT' or not d['admissible']
             or not d['history_safe'] or d['reasons'] or diag['phase']!='WAITING_ON_USER'
             or any(diag[k]!=0 for k in QUEUES)):return old.UNKNOWN,None
        return old.CLEAR,identity
    except (TypeError,KeyError):return old.UNKNOWN,None


class PairGate(old.NativeGate):
    def observe(self):
        with self._lock:
            prior=self._last; previous=self._last_snapshot; self.current=self._snapshot=None
            if prior is not None and prior.phase in (old.WAIT,old.UNKNOWN):
                r=self.transport.query_state()
                if r.status!='query_observation' or r.after is None:raise old.UnverifiedSemanticsError('State refresh failed')
                sn=self.transport.read_current()
                if (sn.session!=prior.session or sn.sequence<=prior.sequence or sn.as_dict()!=r.after.as_dict()
                    or not self.refresh_has_no_game_input(previous,sn)):raise old.StaleFrameError('Input during idle refresh or different frame')
            else:sn=self.transport.read_current()
            record,bridge,scope=self.read_capture(sn)
            cap=verify_capture_record(record,bridge_row=bridge,scope=scope)
            if sn.raw!=bridge['raw'] or cap.evidence['bridge_raw_sha256']!=sn.raw_hash:raise old.StaleFrameError('Different native frame')
            result,mark=phase(cap.payload,sn.raw)
            terminal=(cap.payload.get('screen')=='GAME_OVER' and cap.payload.get('terminal_or_room_complete') is True
                      and (sn.raw.get('game_state') or {}).get('screen_type')=='GAME_OVER')
            if terminal:
                result=old.ORDINARY
            elif prior is not None and prior.phase==old.WAIT and (sn.session,mark)!=self._witness:result=old.UNKNOWN
            if result==old.CLEAR and (sn.session,mark)!=self._witness:result=old.UNKNOWN
            if result==old.WAIT:self._witness=(sn.session,mark)
            elif result!=old.CLEAR:self._witness=None
            self._last_snapshot=self._snapshot=sn
            self._last=self.current=old.NativeFrame(sn.session,sn.sequence,sn.raw_hash,result,terminal)
            return self.current


class NativeGate:
    @classmethod
    def from_logs(cls,transport,native_log):
        return cls(transport,native_log)

    def __init__(self,transport,log):
        self.base=old.NativeGate.from_logs(transport,log)
        self.pair=PairGate(transport,self.base.read_capture,self.base.refresh_has_no_game_input)
        self._chosen=None
    def observe(self):
        # A hold is pinned to the same gate until its own no-input query resolves.
        current=None if self._chosen is None else self._chosen.current
        if current is None or current.phase not in (old.WAIT,old.UNKNOWN):
            sn=self.base.transport.read_current()
            g=sn.raw.get('game_state') or {}
            cs=g.get('combat_state') or {}
            self._chosen=self.pair if not g.get('is_screen_up') and g.get('screen_type')=='NONE' and sources(cs) else self.base
        return self._chosen.observe()
    def step(self,a,*,frame,action_version):
        if self._chosen is None:raise old.StaleFrameError('No current decision')
        return self._chosen.step(a,frame=frame,action_version=action_version)
