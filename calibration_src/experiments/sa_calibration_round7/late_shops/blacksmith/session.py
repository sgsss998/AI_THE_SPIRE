"""Check the exact permanent attack positions and original miscellaneous RNG after a Whetstone sale."""
from dataclasses import replace
from numbers import Integral
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.runtime import StaleFrameError
from silent_env.policy_actions import POLICY_VERSION
from .. import session as base
from ..price_rules import session as values
from ...shop_range.followup import effects as fx
from ...event_results.session import MULTI_UPGRADE
WHET=base.stock.relic_id('WHETSTONE'); OP='checked_shop_whetstone'
attack_types={key:('SKILL' if value=='ATTACK' else 'INELIGIBLE') for key,value in fx.TYPES.items()}
upgrade=bind(fx.paint,TYPES=attack_types)
check_post=bind(fx.extra_buy,paint=upgrade,PAINT=WHET)

def eligible(v):
    return (set(dict(base.stock.relics(v)))<=values.PAID and WHET not in dict(base.stock.relics(v)) and v[23]<40
            and all(face!=MULTI_UPGRADE and count in (0,1) for face,count in base.stock.deck(v)))

def install(engine):
    inner=engine._inner;owner=inner._core._session;show,old=inner._shelf,inner.step
    def shelf():
        f=show();raw=owner._current;v=inner._parent.state.vector
        if (f.page!='SHOP_SCREEN' or f.action_gaps!=(base.stock.GAP,) or f.done or raw.engine_steps!=f.engine_steps
            or v[5:10]!=(20,8,0,1,0) or raw.packet_sha256!=raw.choice_metadata.get('packet_sha256')):return f
        rows=base.shop_rows(v);rights=base.rights(v,rows);cmd=inner._commands
        for i,(slot,row) in enumerate(rows):
            aid=110+i;eid=81+slot
            if aid in cmd or row[:2]!=(2,WHET) or not row[5] or not rights or not eligible(v):continue
            d=raw.choice_metadata['choices'][slot]
            if (d['slot']!=slot or not d['legal'] or not d['described'] or d['sim_action']!=eid or not raw.backend_mask[eid]
                or d['source_ref']['container']!='displayed_shop_slots' or d['parameters']!=row[1:5]
                or not any(b.operation=='shop_internal_slot' and (b.choice_row,b.simulator_id)==(slot,eid) for b in raw.bindings)):continue
            trial=owner._env.clone();source=fx.reader().streams(trial)[1]
            if not (trial.is_valid(eid) and trial.step(eid) and check_post(v,tuple(trial.observe()),slot,source,fx.reader().streams(trial)[1])):continue
            cmd[aid]=(OP,slot);mask=tuple(k in cmd for k in range(len(f.supported_actions)));ok=rights==set(cmd)
            inner._current=replace(f,supported_actions=mask,policy_mask=mask if ok else None,action_gaps=() if ok else (base.stock.GAP,))
            return inner._current
        return f
    def step(a,*,frame_id,action_version):
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0]!=OP:return old(a,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('Whetstone quote expired')
            base.check(action_version==POLICY_VERSION,'Wrong shop action version');inner.delegate._provider.peek()
            v=inner._parent.state.vector;initial=fx.reader().streams(owner._env)[1];slot=op[1]
            w=inner._execute(slot)
            base.check(w.engine_steps==f.engine_steps+1 and check_post(v,w.state.vector,slot,initial,fx.reader().streams(owner._env)[1]),'Whetstone upgrades or RNG moved')
            return inner._shelf()
    inner._shelf=shelf;inner.step=step;return engine
