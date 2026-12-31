"""Retain the original five card bundles at a merchant holding ordinary card-reward relics."""
import json
from dataclasses import replace
from numbers import Integral
from pathlib import Path
from silent_env.runtime import StaleFrameError
from silent_env.policy_actions import POLICY_VERSION
from ...shop_orrery import session as gift
from .. import session as base
REL=json.loads(Path(__file__).with_name('CARD_RECEIPTS.json').read_text())['items']
SAFE={r['wire'] for r in REL.values() if r['ordinary']}

def install(engine):
    inner=engine._inner;owner=inner.delegate;src=inner._core._session
    old_shelf,old_capture,old_step=inner._shelf,owner._capture,inner.step
    pending=None
    def capture(packet):
        nonlocal pending
        if pending is not None and packet.state.vector[6]==2 and owner._reward is None:
            v,slot=pending
            gift.check(gift.purchase(v,packet.state.vector,slot),'Card gifts no longer match their price')
            owner._reward=gift.Orrery(owner._provider,owner._delegate);pending=None
        return old_capture(packet)
    owner._capture=capture
    def shelf():
        f=old_shelf();raw=src._current;v=inner._parent.state.vector
        if (f.page!='SHOP_SCREEN' or f.action_gaps!=(base.stock.GAP,) or raw.engine_steps!=f.engine_steps or v[4:10]!=(1,20,8,0,1,0)
            or raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or not 0<v[22]<=90):return f
        rows=base.shop_rows(v);held=set(dict(base.stock.relics(v)));rights=base.rights(v,rows)
        if not rights or not held<=SAFE or gift.ORRERY in held:return f
        for j,(slot,row) in enumerate(rows):
            aid=110+j;eid=81+slot
            if row[:2]!=(2,gift.ORRERY) or not row[5] or aid in inner._commands:continue
            d=raw.choice_metadata['choices'][slot]
            if (d['slot']!=slot or not d['legal'] or not d['described'] or d['sim_action']!=eid or not raw.backend_mask[eid]
                or d['source_ref']['container']!='displayed_shop_slots' or d['parameters']!=row[1:5]
                or not any(b.operation=='shop_internal_slot' and (b.choice_row,b.simulator_id)==(slot,eid) for b in raw.bindings)):continue
            trial=src._env.clone()
            if not trial.is_valid(eid) or not trial.step(eid):continue
            w=tuple(trial.observe());cards=[w[i:i+6] for i in range(322,412,6)]
            if not (gift.purchase(v,w,slot) and all(x[0]==1 and x[3]==i//3 for i,x in enumerate(cards))
                and w[412:418]==(6,0,0,0,0,1)):continue
            inner._commands[aid]=('r7_more_shop_groups',slot)
            mask=tuple(k in inner._commands for k in range(len(f.supported_actions)));complete=rights==set(inner._commands)
            inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
            return inner._current
        return f
    def step(a,*,frame_id,action_version):
        nonlocal pending
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0]!='r7_more_shop_groups':return old_step(a,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or owner._current is not inner._parent:raise StaleFrameError('Orrery quote changed')
            gift.check(action_version==POLICY_VERSION,'Invalid shop contract');owner._provider.peek();pending=inner._parent.state.vector,op[1]
            try:
                after=inner._execute(op[1]);gift.check(isinstance(owner._reward,gift.Orrery) and after.page=='COMBAT_REWARD','Missing five original bundles')
                return inner._sync(after)
            finally:pending=None
    inner._shelf=shelf;inner.step=step;return engine
