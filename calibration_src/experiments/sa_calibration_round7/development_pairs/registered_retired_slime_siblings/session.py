"""Retain original five positions when a living Spike Slime L splits beside a slain Acid Slime L."""
from dataclasses import replace
from ..registered_child_split_lifecycle import lineage as life
from ..registered_three_shapes.position import read
from ..following_combat.session import decision_pages
from ...dome import descendants as core

def install_engine(e):return e

def acid(raw,rows):
    extra=raw['rows'][2];dead=rows[2]
    return (dead[0]==core.LARGE[1] and dead[1]==dead[3]==0 and dead[4:7]==(1,0,0) and
            extra['slot']==2 and extra['id']+1==dead[0] and extra['hp']==0 and extra['max']==dead[2] and
            extra['move_name']=='ACID_SLIME_L_SPLIT')

def birth(before,f,a,initial,mark):
    if before is None or a!=170 or not before.supported_actions[a] or not mark:return
    x,y=before.state.vector,f.state.vector;old,rows=life.ROWS(x),life.ROWS(y)
    if (x[3:10]!=y[3:10] or y[902]!=x[902]+1 or before.engine_steps+1!=f.engine_steps or
            tuple(z[0] for z in old)!=life.BEFORE or tuple(z[0] for z in rows)!=life.AFTER[0] or
            not acid(initial,old) or life.boss.DOME in x[32:112:2] or mark[1][:3]!=(core.HOUSE.PARENT,0,150)):return
    parent=old[0];size=int(parent[1]-parent[life.POISON])
    if (initial['rows'][0]['move_name']!='SPIKE_SLIME_L_SPLIT' or initial['rows'][0]['max']!=parent[2] or
            not parent[6] or parent[3] or not 0<size<=parent[2]//2 or rows[2][:7]!=old[2][:7]):return
    damage=3*int(life.boss.HOURGLASS in x[32:112:2]);fumes=y[life.poisoned_boss.FUMES]
    if any(z[:7]!=(core.MEDIUM[0],size-damage,size,0,0,0,1) or z[life.POISON]!=fumes or
            any(v for k,v in enumerate(z[10:],10) if k!=life.POISON) for z in rows[:2]):return
    return core.Split(0,int(y[3]),size,mark[1],life.retirement(0,parent,initial['ai']))

def install(owner):
    pages=decision_pages(owner);back=pages._backing;prior=pages._publish;saved=None;active=None
    def publish(f):
        nonlocal saved,active
        before=pages._source;old,saved=saved,None;boss=getattr(pages,'_split_boss_row',None);out=prior(f)
        raw=back._raw;v=f.state.vector
        if (f.done or f.page!='DELEGATED' or v[4:9]!=(1,20,9,1,7) or
                raw is not back._source._current or v[993:1253]!=raw.raw_base[993:1253]):
            active=None;return out
        rows=life.ROWS(v);ids=tuple(z[0] for z in rows)
        if ids not in (life.BEFORE,life.AFTER[0]) or rows[2][6]:
            active=None;return out
        latent=read(back)
        if not acid(latent,rows):
            active=None;return out
        # Lightspeed retains the physically selected Split move on the corpse, but its raw observation omits the intent.
        values=list(out.state.vector);slot=993+2*52
        if values[slot]==core.LARGE[1] and values[slot+1]==0:
            values[slot+7:slot+10]=[core.HOUSE.SPLIT_INTENT,0,0]
            out=pages._current=replace(out,state=replace(out.state,vector=tuple(values)))
        if ids==life.BEFORE:
            saved=(f,latent);active=None
            return out
        env=back._source._env;w=life.boss.battle.r3.ordinary.observer().inspect(env)
        if not life.geometry(rows,w,f.engine_steps,0) or w['has_horn'] or w['has_specimen'] or getattr(back,'_r7_native_slimes',None):
            active=None;return out
        if old and before is old[0]:active=birth(before,f,getattr(pages,'_last_action',None),old[1],boss)
        elif active and (active.floor!=v[3] or rows[0][2]!=active.size or sum(bool(z[6]) for z in rows)!=2):active=None
        if not active:return out
        # By the next turn the previously slain sibling has completed its death animation.
        # The unchanged physical corpse can still carry a stored Weak count even after its display disappeared.
        values=list(out.state.vector)
        if values[slot]==core.LARGE[1] and not values[slot+1]:
            values[slot+10:slot+52]=[0]*42
            out=pages._current=replace(out,state=replace(out.state,vector=tuple(values)))
        back._r7_following_split=active
        if f.action_gaps or f.policy_mask!=f.supported_actions or out.action_gaps not in ((),('death_boundary_unknown',)):return out
        dead={j for j,m in enumerate(w['rows']) if not m['targetable']}
        if not life.boss.battle.checked_bindings(f,raw,env,dead,False):return out
        pages.phase=life.boss.battle.r3.phase.CLEAR
        out=pages._current=replace(out,policy_mask=f.policy_mask,supported_actions=f.supported_actions,action_gaps=())
        return out
    pages._publish=publish
    return owner
