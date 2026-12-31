"""Preserve the existing settled roster when a legal card opens an ordinary one-card discard."""
from dataclasses import replace
from ..following_combat.session import decision_pages,CARDS
from ...death_family import session as battle

OPEN={CARDS[k]+1 for k in ('SURVIVOR','ACROBATICS','DAGGER_THROW')}
def install_engine(e):return e
def stable(w,rows):
    return (w['in_battle'] and w['undecided'] and not w['over'] and w['input'] in (1,2) and
            not any(w[k] for k in ('card_queue','turn_ended','end_queued')) and
            w['physical_order']==list(range(len(w['rows']))) and
            any(m['targetable'] for m in w['rows']) and any(not m['targetable'] for m in w['rows']) and
            all(not any(m[k] for k in ('half_dead','escaping','will_escape')) and
                (m['hp'],m['max'],m['block'],m['targetable'])==(r[1],r[2],r[3],bool(r[6]))
                for m,r in zip(w['rows'],rows)))
def identity(w):
    return (tuple(w['physical_order']),tuple((m['id'],m['max'],m['targetable']) for m in w['rows']))
def install(owner):
    pages=decision_pages(owner);back=pages._backing;prior=pages._publish;sample=None
    def publish(f):
        nonlocal sample
        before=pages._source;old,sample=sample,None;out=prior(f);raw=back._raw;v=f.state.vector
        if (f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or raw is not back._source._current
                or raw.engine_steps!=f.engine_steps or v[993:1253]!=raw.raw_base[993:1253]):return out
        rows=battle.r3.ordinary.rows(v)
        if not any(m[0] and not m[6] for m in rows):return out
        w=battle.r3.ordinary.observer().inspect(back._source._env)
        if w['steps']!=f.engine_steps or not stable(w,rows):return out
        ident=identity(w);act=getattr(pages,'_last_action',None)
        tracked=False
        if (old and before is old[0] and before.state.vector[3:10]==v[3:10] and old[1]==ident and
                before.engine_steps+1==f.engine_steps and type(act) is int and act in old[2]):
            sel=raw.choice_metadata['selection']
            hand=(w['input']==2 and raw.hand_order.active and sel['task_name']=='DISCARD' and
                  sel['pick_count']==1 and not sel['can_pick_zero'])
            confirmed=(w['input']==1 and not w['queue'] and old[3] and act==172)
            if (hand or confirmed) and not f.action_gaps and f.policy_mask==f.supported_actions:
                dead={j for j,m in enumerate(w['rows']) if not m['targetable']}
                if battle.checked_bindings(f,raw,back._source._env,dead,hand):
                    tracked=hand
                    # Editing a hand cannot put a power back on a previously settled dead object.
                    if old[4] is not None:
                        values=list(out.state.vector)
                        for j in dead:
                            start=993+52*j+10
                            for k in range(start,start+42):
                                if old[4][k]==0:values[k]=0
                        out=pages._current=replace(out,state=replace(out.state,vector=tuple(values)))
                    if out.action_gaps==('death_boundary_unknown',):
                        gap=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
                        pages.phase=battle.r3.phase.CLEAR
                        out=pages._current=replace(out,supported_actions=f.supported_actions,
                                                  policy_mask=None if gap else f.policy_mask,action_gaps=gap)
        if tracked:
            sample=(f,ident,{a for a,on in enumerate(f.supported_actions) if on},True,out.state.vector)
        if (w['input']==1 and not w['queue'] and not f.action_gaps and f.policy_mask==f.supported_actions
                and out.action_gaps in ((),('death_boundary_unknown',))):
            # An outer combat rule can certify this frame. Only the next accepted
            # dispatch from this exact frame can consume the provisional sample.
            valid={a for a,bit in enumerate(f.supported_actions) if bit and a<60 and v[1253+6*(a%10)] in OPEN}
            if valid:sample=(f,ident,valid,False,None if out.action_gaps else out.state.vector)
        return out
    if getattr(pages,'_registered_corpse_hand',False):raise ValueError('Missing fresh corpse-hand publisher')
    pages._publish=publish;pages._registered_corpse_hand=True
    return owner
