"""Validate a dying fungus's spores, then report the corpse status after the original enemy turn."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_turn_casualties import causal as turn
from ..registered_death_queue_families.barrier import ordinary
from ..following_combat.session import decision_pages
from experiments.natural_death_parity193 import session as spores
from ...death_family.thief_rewards.observation.build import build

family=turn.horn.family
@lru_cache
def control():
    with TemporaryDirectory() as t:return build(t,Path(__file__).with_name('control.cpp'),'_r7_turn_spore_control')

def install_engine(e):return e
def valid(w):
    return (w['in_battle'] and w['undecided'] and not w['over'] and 2<=len(w['rows'])<=3 and
            w['physical_order']==list(range(len(w['rows']))) and all(m['id']=='FUNGI_BEAST' and not any(m[k] for k in
            ('escaping','will_escape','half_dead')) for m in w['rows']) and not w['has_specimen'] and not w['has_horn'])
def changed(a,b):
    if not (valid(a) and valid(b) and ordinary(b) and b['alive'] and a['alive']==b['alive']+1 and a['turn']+1==b['turn']
            and a['steps']+1==b['steps'] and [(r['id'],r['max']) for r in a['rows']]==[(r['id'],r['max']) for r in b['rows']]):return
    slots=[i for i,(m,n) in enumerate(zip(a['rows'],b['rows'])) if m['targetable']!=n['targetable']]
    if len(slots)!=1:return
    i=slots[0];body=b['rows'][i];old=a['rows'][i];p=old['powers']
    if old['targetable'] and not body['targetable'] and not body['hp'] and not body['block'] and p.get('SPORE_CLOUD')==2 and 0<old['hp']<=p.get('POISON',0):return i

def causal(trial,opening,target,eid,real,after):
    m=opening['rows'][target];dose=m['powers']['SPORE_CLOUD']
    if not control().without_spores(trial,target,opening['steps'],m['max'],m['hp'],dose) or not trial.is_valid(eid) or not trial.step(eid) or trial.done:return False
    other=family.r3.ordinary.observer().inspect(trial)
    if not ordinary(other) or not valid(other) or other['alive']!=after['alive'] or other['turn']!=after['turn']:return False
    for i,(a,b) in enumerate(zip(after['rows'],other['rows'])):
        if i==target:
            powers=dict(a['powers']);powers.pop('SPORE_CLOUD',None)
            if dict(a,powers=powers)!=b:return False
        elif a!=b:return False
    return (real.observe()[spores.VULNERABLE]==trial.observe()[spores.VULNERABLE]+dose and
            turn.direct.blast.counter().same_streams(real,trial) and
            turn.horn.cards(turn.horn.backend(real))==turn.horn.cards(turn.horn.backend(trial)))

def install(owner):
    pages=decision_pages(owner);parent=pages._publish;back=pages._backing;saved=None;body=None
    def publish(f):
        nonlocal saved,body
        before=pages._source;old,saved=saved,None;out=parent(f);raw=back._raw;v=f.state.vector
        if f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993]!=spores.FUNGI or raw is not back._source._current:
            body=None;return out
        env=back._source._env;w=family.r3.ordinary.observer().inspect(env)
        if not valid(w):
            body=None;return out
        op=getattr(pages,'_last_action',None)
        if old and before is old[0] and op in old[3] and before.engine_steps+1==f.engine_steps and before.state.vector[3:10]==v[3:10]:
            prior,trial,start,routes=old;slot=changed(start,w)
            if slot is not None and causal(trial,start,slot,routes[op],env,w):
                body=tuple(v[3:10]),slot,w['rows'][slot]['max'],w['turn']
                dead={i for i,r in enumerate(w['rows']) if not r['targetable']}
                if (out.action_gaps==('death_boundary_unknown',) and not f.action_gaps and f.supported_actions==f.policy_mask
                        and family.checked_bindings(f,raw,env,dead,False)):
                    pages.phase=family.r3.phase.CLEAR;out=pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
            elif (body and ordinary(w) and ordinary(start) and body[3]==w['turn']==start['turn'] and 0<=op<60
                    and turn.direct.roster(w)==turn.direct.roster(start) and out.action_gaps==('death_boundary_unknown',)
                    and not f.action_gaps and f.policy_mask==f.supported_actions):
                dead={i for i,r in enumerate(w['rows']) if not r['targetable']}
                if (family.checked_bindings(f,raw,env,dead,False) and trial.is_valid(routes[op]) and trial.step(routes[op])
                        and tuple(trial.observe())==tuple(env.observe()) and turn.direct.blast.counter().same_streams(trial,env)
                        and turn.horn.moves(turn.horn.backend(trial))==turn.horn.moves(turn.horn.backend(env))
                        and turn.direct.other_state_matches(trial,env)):
                    pages.phase=family.r3.phase.CLEAR;out=pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        if body:
            room,i,size,birth_turn=body
            if room!=tuple(v[3:10]) or i>=len(w['rows']) or w['rows'][i]['targetable'] or w['rows'][i]['max']!=size:body=None
            else:
                values=list(out.state.vector);at=993+52*i
                if values[at]==spores.FUNGI and values[at+1]==0:
                    values[at+10:at+52]=[0]*42;out=pages._current=replace(out,state=replace(out.state,vector=tuple(values)))
        eligible=(w['input']==1 and not w['queue'] and f.supported_actions[170])
        retained=(w['input']==2 and raw.hand_order.active and raw.choice_metadata['selection']['task_name']=='RETAIN' and f.supported_actions[172])
        tracking=body and ordinary(w) and body[3]==w['turn'] and not out.action_gaps and f.supported_actions==out.policy_mask
        if ((eligible or retained) and w['alive']>=2) or tracking:
            target=170 if eligible and w['alive']>=2 else 172 if retained and w['alive']>=2 else None
            table={b.policy_id:b.simulator_id for b in raw.bindings if (b.policy_id==target or tracking and b.policy_id<60 and b.operation=='fixed')
                   and f.supported_actions[b.policy_id] and raw.backend_mask[b.simulator_id]}
            if table:saved=f,env.clone(),w,table
        return out
    pages._publish=publish
    return owner
