"""Cauldron's five separate physical bottles and return to the paid merchant."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from silent_env.runtime import StaleFrameError
from silent_env.policy_actions import POLICY_VERSION
from ...shop_orrery import session as original
from ...shop_range.followup import effects
from ...death_family.thief_rewards.observation.build import build
from .. import session as base
from .orrery import SAFE
require=original.require
POT=base.stock.relic_id('CAULDRON')
@lru_cache(maxsize=1)
def kernel():
    with TemporaryDirectory() as tmp:return build(tmp,Path(__file__).parent/'merchant.cpp','_r7_store_cauldron')

def roll(prior):
    rand=effects.Sequence(prior);names=[effects.POOL[rand.integer(len(effects.POOL))]['wire'] for i in range(5)]
    return names,rand.state()

def sheet(p,provider):
    b=p.base;r=provider.backend._current
    require(not p.event and not r.done and p.step_count==r.engine_steps and b[5:10]==(20,2,0,1,0)
        and r.packet_sha256==r.choice_metadata['packet_sha256'] and b==r.raw_base,'Changed shop gifts')
    rows=[]
    for i,d in enumerate(r.choice_metadata['choices']):
        off=322+6*i;x=b[off:off+6];ref=d['source_ref'];eid=81+i
        require(d['slot']==ref['public_slot']==i and ref['base_offset']==off and ref['container']=='displayed_reward_actions'
            and d['kind']==x[0] and d['sim_action']==eid and d['parameters']==x[1:5] and d['described']
            and d['legal']==p.mask146[eid]==bool(x[5]) and x[2:5]==(0,0,0),'Missing bottled gift binding')
        if x[0]==3:require(d['kind_name']=='POTION' and x[1] in base.stock.POTION_IDS,'Unknown potion')
        else:require(d['kind_name']=='SKIP' and x==(6,0,0,0,0,1),'Unexpected Cauldron reward')
        rows.append(x)
    require(1<=len(rows)<=6 and rows[-1][0]==6 and not any(b[322+6*len(rows):706]),'Extraneous store rewards')
    return rows

class Cauldron(original.Orrery):
    def __init__(self,provider,core,expected):
        self.provider=provider;self.core=core;self.p=provider.peek();self.rows=self._read()
        require([int(x[1]) for x in self.rows[:-1]]==expected,'Different potion roll or order')
        self.bundle=None;self.memory=set();self.active=True;self._publish()
        kernel().retain_merchant(provider.backend._env)
    def _read(self):return sheet(self.p,self.provider)

def offer(v,w,slot):
    row=base.row_at(v,slot)
    return (row[0:2]==(2,POT) and v[:2]==w[:2] and w[2]==v[2]-row[3] and v[3:6]==w[3:6]
       and w[5:10]==(20,2,0,1,0) and w[16:23]==v[16:23] and base.stock.deck(w)==base.stock.deck(v)
       and base.stock.relics(w)==base.stock.relics(v)+((POT,0),))

def install(engine):
    inner=engine._inner;owner=inner.delegate;src=inner._core._session
    old_shelf,old_capture,old_step=inner._shelf,owner._capture,inner.step
    pending=None
    def capture(packet):
        nonlocal pending
        if pending is not None and packet.state.vector[6]==2 and owner._reward is None:
            v,slot,potions,rng=pending
            require(offer(v,packet.state.vector,slot) and effects.reader().streams(src._env)[0]==rng,'Cauldron price, relic or RNG disagrees')
            owner._reward=Cauldron(owner._provider,owner._delegate,potions);pending=None
        return old_capture(packet)
    owner._capture=capture
    def shelf():
        f=old_shelf();v=inner._parent.state.vector;raw=src._current
        if (f.page!='SHOP_SCREEN' or f.action_gaps!=(base.stock.GAP,) or raw.engine_steps!=f.engine_steps
            or v[4:10]!=(1,20,8,0,1,0) or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):return f
        rows=base.shop_rows(v);held=set(dict(base.stock.relics(v)));rights=base.rights(v,rows)
        if not rights or not held<=SAFE or POT in held or base.stock.SOZU in held:return f
        for j,(slot,row) in enumerate(rows):
            aid=110+j;eid=81+slot
            if row[:2]!=(2,POT) or not row[5] or aid in inner._commands:continue
            d=raw.choice_metadata['choices'][slot]
            if (d['slot']!=slot or not d['legal'] or not d['described'] or d['sim_action']!=eid or not raw.backend_mask[eid]
                or d['source_ref']['container']!='displayed_shop_slots' or d['parameters']!=row[1:5]
                or not any(b.operation=='shop_internal_slot' and (b.choice_row,b.simulator_id)==(slot,eid) for b in raw.bindings)):continue
            trial=src._env.clone();expected,after=roll(effects.reader().streams(trial)[0])
            if not (trial.is_valid(eid) and trial.step(eid)):continue
            w=tuple(trial.observe());potions=[int(w[i+1]) for i in range(322,706,6) if w[i]==3]
            if not (offer(v,w,slot) and potions==expected and effects.reader().streams(trial)[0]==after):continue
            inner._commands[aid]=('r7_shop_cauldron',slot)
            mask=tuple(k in inner._commands for k in range(len(f.supported_actions)));complete=rights==set(inner._commands)
            inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
            return inner._current
        return f
    def step(a,*,frame_id,action_version):
        nonlocal pending
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0]!='r7_shop_cauldron':return old_step(a,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or owner._current is not inner._parent:raise StaleFrameError('Purchased Cauldron changed')
            require(action_version==POLICY_VERSION,'Invalid shop contract');owner._provider.peek()
            pending=(inner._parent.state.vector,op[1],*roll(effects.reader().streams(src._env)[0]))
            try:
                after=inner._execute(op[1]);require(isinstance(owner._reward,Cauldron) and after.page=='COMBAT_REWARD','Missing inventory')
                return inner._sync(after)
            finally:pending=None
    inner._shelf=shelf;inner.step=step;return engine
