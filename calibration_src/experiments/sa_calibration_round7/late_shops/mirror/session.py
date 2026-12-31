"""Bind Dolly's Mirror to the complete permanent deck and each concrete offer on that deck."""
from dataclasses import replace
from numbers import Integral
from experiments.wing_removal_640.session import observer
from silent_env.runtime import StaleFrameError
from silent_env.policy_actions import POLICY_VERSION
from .. import session as base
from ..gifts.orrery import SAFE
MIRROR=base.stock.relic_id('DOLLYS_MIRROR')
REACTIVE={base.stock.relic_id(n) for n in ('CERAMIC_FISH','OMAMORI','DARKSTONE_PERIAPT')}
def pick_rows(v):
    return tuple((int(v[i+1]),int(v[i+2])) for i in range(322,706,6) if v[i]==1)
def install(engine):
    inner=engine._inner;src=inner._core._session
    old_shelf,old_mirror,old_step=inner._shelf,inner._mirror,inner.step
    def shelf():
        f=old_shelf();raw=src._current;v=inner._parent.state.vector
        if (f.page!='SHOP_SCREEN' or f.action_gaps!=(base.stock.GAP,) or raw.engine_steps!=f.engine_steps or v[5:10]!=(20,8,0,1,0)
            or raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or not 0<v[22]<60):return f
        held=set(dict(base.stock.relics(v)));rows=base.shop_rows(v);rights=base.rights(v,rows)
        if not rights or not held<=SAFE or held&REACTIVE or MIRROR in held:return f
        for j,(slot,row) in enumerate(rows):
            eid,aid=81+slot,110+j
            if aid in inner._commands or row[:2]!=(2,MIRROR) or not row[5]:continue
            d=raw.choice_metadata['choices'][slot]
            if (d['slot']!=slot or not d['legal'] or not d['described'] or d['sim_action']!=eid or not raw.backend_mask[eid]
                or d['source_ref']['container']!='displayed_shop_slots' or d['parameters']!=row[1:5]
                or not any(b.operation=='shop_internal_slot' and (b.choice_row,b.simulator_id)==(slot,eid) for b in raw.bindings)):continue
            trial=src._env.clone()
            if not trial.is_valid(eid) or not trial.step(eid):continue
            w=tuple(trial.observe())
            if (w[:3]!=(v[0],v[1],v[2]-row[3]) or w[6]!=4 or w[26:29]!=(5,1,0)
                or base.stock.relics(w)!=base.stock.relics(v)+((MIRROR,0),) or base.stock.deck(v)!=base.stock.deck(w)
                or pick_rows(w)!=base.stock.deck(v) or v[16:22]!=w[16:22]):continue
            cards=list(observer().deck(trial));covered=True
            for index,card in enumerate(cards):
                check_run=trial.clone();selected=81+index
                if not (check_run.is_valid(selected) and check_run.step(selected)):
                    covered=False;break
                result=tuple(check_run.observe())
                if (result[6]!=8 or result[:3]!=w[:3] or result[16:22]!=w[16:22] or base.stock.relics(result)!=base.stock.relics(w)
                    or list(observer().deck(check_run))!=cards+[(*card[:3],False)]):
                    covered=False;break
            if not covered:continue
            inner._commands[aid]=('buy',slot)
            mask=tuple(k in inner._commands for k in range(len(f.supported_actions)));complete=rights==set(inner._commands)
            inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
            return inner._current
        return f
    def mirror():
        f=old_mirror();v=inner._parent.state.vector;raw=src._current;commands=inner._commands
        if ((set(dict(base.stock.relics(v)))-{MIRROR})-SAFE or set(dict(base.stock.relics(v)))&REACTIVE or f.page!='SHOP_MIRROR_SELECT' or raw.engine_steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']
            or list(inner._mirror_slots)!=list(range(int(v[22]))) or pick_rows(v)!=base.stock.deck(v)):return f
        rights=set(range(110,110+len(inner._mirror_slots)));source={(b.policy_id,b.simulator_id) for b in raw.bindings}
        for j,potion in enumerate(v[17:17+int(v[16])]):
            if not potion:continue
            if potion not in base.stock.POTION_IDS:return f
            rights.add(105+j)
            if (105+j,75+j) in source and raw.backend_mask[75+j]:commands[105+j]=('r7_drop_inside_mirror',j)
            if potion in base.stock.OUTSIDE:rights.add(70+j)
        mask=tuple(k in commands for k in range(len(f.supported_actions)));complete=rights==set(commands)
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return inner._current
    def step(a,*,frame_id,action_version):
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            f=inner._current
            if not f or f.page!='SHOP_MIRROR_SELECT' or not isinstance(op,tuple):return old_step(a,frame_id=frame_id,action_version=action_version)
            if f.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('Mirror target has changed')
            base.check(action_version==POLICY_VERSION,'Wrong mirror version');inner.delegate._provider.peek();v=inner._parent.state.vector
            if op[0]=='r7_drop_inside_mirror':
                prev=inner._parent;inner._current=None;inner._parent=inner.delegate.step(a,frame_id=prev.frame_id,action_version=prev.action_version)
                w=inner._parent.state.vector;belt=list(v[17:22]);belt[op[1]]=0
                base.check(w[:17]==v[:17] and w[17:22]==tuple(belt) and w[22:]==v[22:],'Discard changed a mirror choice')
                return inner._mirror()
            if op[0]!='duplicate':return old_step(a,frame_id=frame_id,action_version=action_version)
            index=inner._mirror_slots[op[1]];cards=list(observer().deck(src._env));chosen=cards[index]
            end=old_step(a,frame_id=frame_id,action_version=action_version);new=list(observer().deck(src._env))
            base.check(new==cards+[(*chosen[:3],False)],'The cloned card face, upgrades or permanent value changed')
            return end
    inner._shelf=shelf;inner._mirror=mirror;inner.step=step;return engine

def project(frame,engine):
    f=base.project(frame,engine);inner=engine._inner._current
    if (f.page=='SHOP_MIRROR_SELECT' and inner and inner.page==f.page and inner.engine_steps==f.engine_steps and inner.policy_mask is not None
        and not set(f.action_gaps)-{base.stock.GAP} and f.supported_actions[:len(inner.supported_actions)]==inner.supported_actions
        and not any(f.supported_actions[len(inner.supported_actions):])):return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
