"""Keep a certified fungal corpse inert while a one-card Liquid Memories grid is open."""
from dataclasses import replace
from ...death_family import session as battle
from ...liquid_memories.single import session as memory
from ..retail_combat.retained_split import decision_pages
from ..gremlin_thieves.probe import FIELD

SPORE=battle.STATUS['SPORE_CLOUD']
WEAK=battle.STATUS['WEAK']
MUSHROOM=battle.MONSTERS['FUNGI_BEAST']+1
UNKNOWN=('death_boundary_unknown',)

def board(e,f,mode):
    v=f.state.vector;raw=e._raw;env=e._source._env
    if (f.done or v[5:8]!=(20,9,1) or raw is not e._source._current or raw.engine_steps!=f.engine_steps
            or raw.raw_base[993:1253]!=v[993:1253] or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):
        return None
    rows=battle.r3.ordinary.rows(v)
    if tuple(r[0] for r in rows)!=(MUSHROOM,MUSHROOM,MUSHROOM,0,0):return None
    w=battle.r3.ordinary.observer().inspect(env)
    if (w['steps']!=f.engine_steps or w['input']!=mode or w['physical_order']!=[0,1,2] or w['alive']!=2 or
            not w['undecided'] or not w['in_battle'] or any(w[k] for k in ('card_queue','queue','turn_ended','end_queued','over','has_horn','has_specimen'))):
        return None
    dead=tuple(i for i,m in enumerate(w['rows']) if not m['targetable'])
    if len(dead)!=1 or v[FIELD['status_vulnerable']]<=0:return None
    for m,r in zip(w['rows'],rows):
        if (m['id']!='FUNGI_BEAST' or (m['hp'],m['max'],m['block'],m['targetable'])!=(*r[1:4],bool(r[6]))
                or any(m[k] for k in ('escaping','will_escape','half_dead'))):return None
    corpse=rows[dead[0]]
    if corpse[1] or corpse[3] or corpse[SPORE]!=2 or any(corpse[k] for k in range(10,52) if k not in (SPORE,WEAK)):
        return None
    return dead[0]

def attach(owner):
    pages=decision_pages(owner);lower=pages._publish;e=pages._backing;pending=None;last_public=None
    def apply(f):
        nonlocal pending
        before=pages._source;prior,pending=pending,None
        visible=last_public[1] if last_public and last_public[0] is before else None
        a=getattr(pages,'_last_action',None)
        out=lower(f)
        if before is None or type(a) is not int or before.engine_steps+1!=f.engine_steps:return out
        v=f.state.vector;old=before.state.vector
        if old[3:10]!=v[3:10] or old[5:8]!=(20,9,1) or old[993:1253]!=v[993:1253]:return out
        if f.page==memory.PAGE:
            if (before.page!='DELEGATED' or visible is None or visible.action_gaps or visible.policy_mask!=visible.supported_actions
                    or not 70<=a<75 or not visible.supported_actions[a] or old[17+a-70]!=memory.POTION or
                    any(v[17:22]) or memory.BARK in v[32:112:2] or out.action_gaps!=UNKNOWN or any(out.supported_actions)):
                return out
            j=board(e,f,2);receipt=getattr(e,'_single_memory',None)
            if j is None or not receipt:return out
            raw,hand,pile=receipt
            # Recheck the established original-object grid contract and the public mask after the fatality.
            empty=tuple(False for _ in f.supported_actions)
            witness=memory.eligible(e,before,a,replace(f,page='DELEGATED',supported_actions=empty))
            menu=tuple(110<=n<110+len(pile) for n in range(len(empty)))
            if (witness!=receipt or f.action_gaps or f.policy_mask!=menu or f.supported_actions!=menu
                    or old[:16]!=v[:16] or old[22:26]+old[27:32]!=v[22:26]+v[27:32] or old[32:112]!=v[32:112]):
                return out
            past=visible.state.vector[993:1253];pending=(f,j,hand,pile,past)
        elif prior and before is prior[0] and f.page=='DELEGATED':
            opened,j,hand,pile,past=prior
            if not 110<=a<110+len(pile) or not before.supported_actions[a] or board(e,f,1)!=j:return out
            index=a-110;target=pile[index];returned=(*target[:4],min(target[4],0),*target[5:])
            if (memory.objects(e._source._env)!=(hand+(returned,),pile[:index]+pile[index+1:]) or
                    f.action_gaps or f.policy_mask!=f.supported_actions or out.action_gaps not in ((),UNKNOWN)
                    or not battle.checked_bindings(f,e._raw,e._source._env,{j},False)):
                return out
        else:return out
        state=list(out.state.vector);state[993:1253]=past
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(state)),supported_actions=f.supported_actions,
            policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    def publish(f):
        nonlocal last_public
        out=apply(f);last_public=(f,out)
        return out
    pages._publish=publish
    return owner
