"""Recover public shapes after Panache settles behind a mandatory discard."""
from dataclasses import replace
from experiments.sa_calibration_round7.death_family import session as family
from experiments.sa_calibration_round7.deep_state.city_parties.session import inspector
from ..fairy import hand as fairy_hand
from ..fairy.retain import session as retain
from ...discard import session as discard
NAMES=('EXPLODER','SPIKER','SPHERIC_GUARDIAN')
CHECK=inspector(NAMES,NAMES,('BARRICADE','ARTIFACT'))
PANACHE=974

def settled(before,frame,old_raw,last):
    v=frame.state.vector
    prior=before.state.vector
    if (last!=172 or not before.supported_actions[172] or prior[902]!=v[902] or not v[PANACHE]
            or v[PANACHE]!=prior[PANACHE] or not old_raw or old_raw['task_name']!='DISCARD'
            or not old_raw['combat_select_active'] or not old_raw['multi_task']):
        return False
    a=family.r3.ordinary.rows(prior)[:3]
    b=family.r3.ordinary.rows(v)[:3]
    if any((family.MONSTERS[name]+1)!=old[0] or (old[0],old[2])!=(new[0],new[2])
           or old[1]<=0 for name,old,new in zip(NAMES,a,b,strict=True)):
        return False
    damage=int(v[PANACHE])
    return (b[0][1]==0 and all((new[1],new[3])==(max(0,old[1]-max(damage-old[3],0)),max(0,old[3]-damage))
                                for old,new in zip(a,b,strict=True)) and all(r[1]>0 for r in b[1:]))

def attach(owner):
    node=owner
    while not isinstance(node,family.r3.TransitionSession):
        node=next((vars(node)[n] for n in ('delegate','base','owner','_owner') if n in vars(node)),None)
        if node is None:raise RuntimeError('Missing combat decision publisher')
    pages=node.pages
    if pages._source is not None or getattr(pages,'_panache_shapes',False):raise RuntimeError('Install once before reset')
    previous=pages._publish
    selection=None
    record=None
    def publish(f):
        nonlocal selection,record
        before=pages._source
        aid=getattr(pages,'_last_action',None)
        out=previous(f)
        v=f.state.vector
        e=pages._backing
        raw=e._raw
        old_selection=selection
        selection=dict(raw.choice_metadata['selection']) if raw else None
        if (before is None or f.done or v[4:9]!=(3,20,9,1,5) or before.state.vector[3:10]!=v[3:10]):
            record=None
            return out
        if (f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions or raw is not e._source._current
                or pages._source is not f or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]):
            return out
        rows=family.r3.ordinary.rows(v)
        if tuple(r[0] for r in rows if r[0])!=tuple(family.MONSTERS[k]+1 for k in NAMES):
            record=None
            return out
        key=(v[3],tuple(r[2] for r in rows[:3]))
        if record!=key:
            if not settled(before,f,old_selection,aid):return out
            record=key
        w=family.r3.ordinary.observer().inspect(e._source._env)
        split=CHECK(f,w)
        if not split or split[1] or 0 not in split[0]:return out
        if out.action_gaps not in (('death_boundary_unknown',),('additional_hand_replacement_unverified',)):return out
        if w['input']==1 and not w['queue']:
            bound=family.checked_bindings(f,raw,e._source._env,set(split[0]),False)
        elif w['input']==2 and raw.hand_order.active:
            bound=fairy_hand.menu(f,raw,e._source._env) or discard.menu(e,f,raw) or retain.physical(f,raw,e._source._env)
        else:bound=False
        if not bound:return out
        values=list(out.state.vector)
        for dead in split[0]:
            i=993+52*dead
            if before.state.vector[i+1]==0:values[i+10:i+52]=[0]*42
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(values)),supported_actions=f.supported_actions,
                               policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    pages._panache_shapes=True
    return owner
