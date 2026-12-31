"""Recognize a lethal Repulsor poison tick, Spiker's buff, and a scheduled Exploder suicide behind Dome."""
from dataclasses import replace
from functools import lru_cache
from tempfile import TemporaryDirectory
from pathlib import Path
from ..death_causes import blast
from ..following_combat.session import decision_pages,CARDS,RELICS
from ..gremlin_thieves.probe import FIELD
from ..registered_enemy_exits import session as previous
from ...combat_edges.last_stops.choices.session import probe
from ...shop_range.followup.effects import Sequence
from . import position
from ..fixed_hand_bottles.session import reader as full_cards
battle=previous.battle;ROWS=battle.r3.ordinary.rows;POISON=battle.STATUS['POISON'];THORN=battle.STATUS['THORNS']
KINDS={name:battle.MONSTERS[name]+1 for name in ('REPULSOR','SPIKER','EXPLODER')}
DAZED=CARDS['DAZED']+1
@lru_cache
def editor():
    with TemporaryDirectory() as d:return previous.build(d,Path(__file__).with_name('settle.cpp'),'_three_shapes_settle')
def inspect(env):
    return position.observer().read(env)
def parse(v):
    if v[5:8]!=(20,9,1) or RELICS['RUNIC_DOME']+1 not in v[32:112:2]:return None
    rows=[r for r in ROWS(v) if r[0]]
    if len(rows)!=3 or {r[0] for r in rows}!=set(KINDS.values()) or any(not r[6] or r[3] or r[5] for r in rows):return None
    j={name:next(k for k,r in enumerate(rows) if r[0]==wire) for name,wire in KINDS.items()}
    a,b,c=[rows[j[k]] for k in ('REPULSOR','SPIKER','EXPLODER')]
    if not(0<a[1]<=a[POISON] and 1<a[POISON] and b[1]>b[POISON]>1 and c[1]>c[POISON]>1 and b[THORN]>0):return None
    if any(any(r[off] for key,off in battle.STATUS.items() if key not in ('POISON','THORNS')) for r in rows):return None
    if a[THORN] or c[THORN] or v[FIELD['status_intangible']]!=1 or v[900]<1 or v[FIELD['status_noxious_fumes']]<=0:return None
    return j
def cards(env):return probe().cards(env,env.steps)
def settlement(before,trial,positions):
    v=tuple(before.observe());p=tuple(trial.observe());j=positions
    pre=inspect(before);post=inspect(trial)
    if not (pre['rows'][j['EXPLODER']]['move_name']=='EXPLODER_EXPLODE' and pre['rows'][j['SPIKER']]['move_name']=='SPIKER_SPIKE' and
            post['rows'][j['SPIKER']]['move_name'] in ('SPIKER_CUT','SPIKER_SPIKE')):return ()
    old,new=ROWS(v),ROWS(p);sp=j['SPIKER'];o,n=old[sp],new[sp]
    if (v[3:8]!=p[3:8] or v[:3]!=p[:3] or p[902]!=v[902]+1 or p[900] or p[FIELD['status_intangible']] or p[FIELD['status_energized']] or
            p[FIELD['status_noxious_fumes']]!=v[FIELD['status_noxious_fumes']] or n[:1]+n[2:3]!=o[:1]+o[2:3] or
            n[1]!=o[1]-o[POISON] or n[POISON]!=o[POISON]-1+v[FIELD['status_noxious_fumes']] or n[THORN]!=o[THORN]+2 or not n[6]):return ()
    energy=3+sum(RELICS[k]+1 in v[32:112:2] for k in ('RUNIC_DOME','COFFEE_DRIPPER'))+int(v[FIELD['status_energized']])
    if p[901]!=energy:return ()
    rows=[]
    for id in ('REPULSOR','EXPLODER'):
        slot=j[id];a,b=old[slot],new[slot]
        if a[:1]+a[2:3]!=b[:1]+b[2:3] or b[1] or b[3] or not b[4] or b[6] or b[POISON]!=a[POISON]-1:return ()
        rows.append((slot,int(b[0]),int(b[2]),int(b[POISON])))
    h,discard,draw,nightmares,amounts=cards(before);fresh,spent,left,next_nightmares,next_amounts=cards(trial)
    if nightmares!=next_nightmares or amounts!=next_amounts:return ()
    exhaust=full_cards().exhaust(before);out=full_cards().exhaust(trial)
    if not h or any(c[0]!=DAZED for c in h) or len(draw)<5 or fresh!=list(reversed(draw[-5:])) or left!=draw[:-5] or spent!=discard:return ()
    if out!=exhaust+list(reversed(h)):return ()
    if pre['card']!=post['card'] or pre['shuffle']!=post['shuffle']:return ()
    rng=Sequence(tuple(int(x)%(1<<64) for x in pre['ai']))
    rng.integer(100);rng.integer(100)
    if tuple(rng.state())!=tuple(int(x)%(1<<64) for x in post['ai']):return ()
    return tuple(rows)
def install_engine(engine):
    src=engine._source
    if getattr(src,'_three_shapes_active',False):return engine
    prior=src.step;capture=src._capture;pending=None
    def step(a,*,frame_id):
        nonlocal pending
        with src._lock:
            raw=src._current
            if a==170 and raw is not None and raw.frame_id==frame_id:
                slots=parse(raw.raw_base)
                if slots and any(b.policy_id==a and b.simulator_id==80 and b.operation=='fixed' for b in raw.bindings):
                    t=src._env.clone()
                    if t.is_valid(80) and t.step(80) and not t.done:
                        evidence=settlement(src._env,t,slots)
                        if evidence and editor().clear_poison(t,evidence):pending=(raw.engine_steps+1,evidence)
            try:return prior(a,frame_id=frame_id)
            finally:pending=None
    def current():
        nonlocal pending
        if pending and src._env.steps==pending[0]:
            tick,rows=pending;pending=None
            if not editor().clear_poison(src._env,rows):raise RuntimeError('The original dual casualty changed in the live instance')
            src._shapes_receipt=(tick,tuple(r[0] for r in rows))
        return capture()
    src._capture=current;src.step=step;src._three_shapes_active=True;return engine
def install(owner):
    pages=decision_pages(owner);back=pages._backing;prior=pages._publish;confirmed=None
    if pages._source is not None or getattr(pages,'_shapes_verified',False):raise ValueError('Attach before reset')
    def publish(f):
        nonlocal confirmed
        out=prior(f);v=f.state.vector;raw=back._raw;env=back._source._env
        if f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or raw is not back._source._current or raw.engine_steps!=f.engine_steps:
            confirmed=None;return out
        roster=tuple((int(r[0]),int(r[2])) for r in ROWS(v) if r[0])
        if len(roster)!=3 or {x[0] for x in roster}!=set(KINDS.values()):confirmed=None;return out
        dead=tuple(i for i,r in enumerate(ROWS(v)) if r[0] and not r[1] and r[4] and not r[6]);key=(v[3:8],roster,dead)
        stamp=getattr(back._source,'_shapes_receipt',None)
        if stamp and stamp[0]==f.engine_steps and sorted(stamp[1])==list(dead):confirmed=key
        if confirmed!=key or len(dead)!=2 or out.action_gaps!=('death_boundary_unknown',) or f.action_gaps or f.supported_actions!=f.policy_mask:return out
        w=battle.r3.ordinary.observer().inspect(env)
        if (w['physical_order']!=[0,1,2] or w['alive']!=1 or w['input']!=1 or not w['undecided'] or
           any(w[k] for k in ('over','queue','card_queue','turn_ended','end_queued')) or
           any(m[k] for m in w['rows'] for k in ('escaping','half_dead','will_escape')) or
           not battle.checked_bindings(f,raw,env,set(dead),False)):return out
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish;pages._shapes_verified=True;return owner
