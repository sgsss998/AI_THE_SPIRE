"""Advance the public wait only when an observed ordinary card spans the original fade."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import timers
TOKEN='observed_struck_creature_timer_elapsed'
def witnessed(row,f):
    m=getattr(f,'strike_clock',None)
    if not m or m.phase!='after_card' or not f.supported_actions[223]:return
    before=row['before']['raw']['game_state'];after=row['after']['raw']['game_state']
    cb=before.get('combat_state') or {};ca=after.get('combat_state') or {}
    if before['screen_type']!='NONE' or after['screen_type']!='NONE' or before['floor']!=after['floor'] or cb.get('turn')!=ca.get('turn'):return
    split=row['command'].split()
    if len(split)!=2 or split[0]!='play' or not split[1].isdigit():return
    left=cb['hand'];ix=int(split[1])-1
    if not 0<=ix<len(left) or left[ix]['id']!=('Noxious Fumes' if m.field==timers.POISON else 'Defend_G'):return
    ls,rs=cb['monsters'],ca['monsters'];now=timers.actors(f.state.vector)
    if len(ls)!=len(rs) or len(rs)!=len(now):return
    if any((l['id'],l['max_hp'],l['current_hp'],l['is_gone'])!=(r['id'],r['max_hp'],r['current_hp'],r['is_gone']) for l,r in zip(ls,rs)):return
    k=m.slot;old,new=ls[k],rs[k]
    if (new['current_hp'] or new['max_hp']!=m.head[2] or not new['is_gone'] or new['half_dead'] or
            any(z['powers']!=r['powers'] for i,(z,r) in enumerate(zip(ls,rs)) if i!=k) or
            new['powers'] or {p['id']:p['amount'] for p in old['powers']}!={('Poison' if m.field==timers.POISON else 'Weakened'):m.stacks}):return
    return dict(source=row['before'].get('raw_hash'),observed=row['after'].get('raw_hash'),slot=k,stacks=m.stacks)
def wrap(previous):
    def replay(*args,**kw):
        orig=previous.__globals__['invocations'];original_step=previous.__globals__['step'];current={}
        def step(s,f,a):
            n=original_step(s,f,a);current['after']=n;return n
        def received(row,calls):
            yield from orig.received(row,calls)
            if evidence:=witnessed(row,current.get('after')):
                yield TOKEN,dict(kind=TOKEN,evidence=evidence)
        def binding(row,raw,f,e):
            if raw.get('kind')==TOKEN:
                evidence=witnessed(row,f)
                if not evidence or raw['evidence']!=evidence:raise ValueError('Original corpse timer is not bound to this transition')
                return 223,evidence
            return orig.binding(row,raw,f,e)
        invocations=SimpleNamespace(**dict(vars(orig),received=received,binding=binding))
        return bind(previous,step=step,invocations=invocations)(*args,**kw)
    return replay
