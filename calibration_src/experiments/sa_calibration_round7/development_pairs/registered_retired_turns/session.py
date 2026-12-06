"""Require identical live actors, draws and random streams when prior corpses cross an enemy turn."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_ordinary_lethal import causal
from ..following_combat.session import decision_pages
from ...death_family.thief_rewards.observation.build import build
family=causal.horn.family
ACTORS={'CULTIST','CHOSEN','SNEAKY_GREMLIN','MAD_GREMLIN','FAT_GREMLIN','SHIELD_GREMLIN','GREMLIN_WIZARD',
        'FUNGI_BEAST','JAW_WORM','SPIKE_SLIME_M','GREEN_LOUSE','RED_LOUSE'}
IDS={family.MONSTERS[k]+1 for k in ACTORS}

@lru_cache
def editor():
    with TemporaryDirectory() as folder:return build(folder,Path(__file__).with_name('control.cpp'),'_r7_retired_turn_control')

def settled(w):
    actors=w['rows']
    return (w['in_battle'] and w['undecided'] and w['input']==1 and not any(w[k] for k in ('queue','card_queue','over','turn_ended','end_queued'))
            and 0<w['alive']<len(actors) and bool(w['has_horn'])!=bool(w['has_specimen']) and
            w['physical_order']==list(range(len(actors))) and all(m['id'] in ACTORS and not any(m[k] for k in ('half_dead','escaping','will_escape'))
                and (m['targetable'] or (m['hp']<=0 and m['block']==0)) for m in actors))

def identity(w):return tuple((r['id'],r['max'],r['targetable']) for r in w['rows'])

def control(trial,eid,pre,real):
    dead=[j for j,m in enumerate(pre['rows']) if not m['targetable']]
    for j in dead:
        row=pre['rows'][j]
        if not editor().clear_retired(trial,pre['turn'],trial.steps,j,family.MONSTERS[row['id']],row['max']):return False
    inspect=family.r3.ordinary.observer().inspect
    if any(inspect(trial)['rows'][j]['powers'] for j in dead):return False
    if not trial.is_valid(eid) or not trial.step(eid):return False
    a,b=inspect(real),inspect(trial)
    if not settled(b) or identity(a)!=identity(b) or a['turn']!=b['turn']:return False
    if any(x!=y for j,(x,y) in enumerate(zip(a['rows'],b['rows'])) if j not in dead):return False
    if any(a[k]!=b[k] for k in a if k!='rows'):return False
    v,w=real.observe(),trial.observe()
    for j in dead:
        start=993+52*j
        if tuple(v[start:start+10])!=tuple(w[start:start+10]):return False
    if any(b['rows'][j]['powers'] for j in dead):return False
    return (causal.other_state_matches(real,trial) and causal.horn.moves(causal.horn.backend(real))==causal.horn.moves(causal.horn.backend(trial))
            and causal.blast.counter().same_streams(real,trial))

def install_engine(e):return e
def install(owner):
    pages=decision_pages(owner);back=pages._backing;parent=pages._publish;saved=None
    def publish(f):
        nonlocal saved
        last=saved;saved=None;before=pages._source;out=parent(f);v=f.state.vector
        if (f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993] not in IDS or f.action_gaps or f.policy_mask!=f.supported_actions):return out
        raw=back._raw;env=back._source._env
        if raw is not back._source._current or raw.engine_steps!=f.engine_steps or v[993:1253]!=raw.raw_base[993:1253]:return out
        w=family.r3.ordinary.observer().inspect(env)
        if not settled(w):return out
        dead={j for j,m in enumerate(w['rows']) if not m['targetable']};active=False
        if (last and before is last[0] and before.engine_steps+1==f.engine_steps and v[3:10]==before.state.vector[3:10] and
            identity(last[1])==identity(w) and out.action_gaps in ((),('death_boundary_unknown',))):
            old_found,options,prior=last[2:];a=getattr(pages,'_last_action',None)
            cross=a==170 and w['turn']==last[1]['turn']+1
            same=old_found and w['turn']==last[1]['turn']
            if (a in options and (cross or same) and family.checked_bindings(f,raw,env,dead,False)
                    and control(prior,options[a],last[1],env)):
                values=list(out.state.vector)
                for j in dead:
                    at=993+52*j+10;values[at:at+42]=[0]*42
                pages.phase=family.r3.phase.CLEAR
                out=pages._current=replace(out,state=replace(out.state,vector=tuple(values)),supported_actions=f.supported_actions,
                                            policy_mask=f.policy_mask,action_gaps=())
                active=True
        if not out.action_gaps and out.policy_mask==f.supported_actions:
            options={b.policy_id:b.simulator_id for b in raw.bindings if b.operation=='fixed' and f.supported_actions[b.policy_id]
                     and (active or b.policy_id==170)}
            if options:saved=f,w,active,options,env.clone()
        return out
    pages._publish=publish
    return owner
