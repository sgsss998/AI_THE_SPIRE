"""Restore the combat menu after returning exactly one discard card over a settled casualty."""
from dataclasses import replace
from ..registered_setup_optional.session import board
from ..mushroom_discard_picker import session as base
from ..retail_combat.retained_split import decision_pages

battle=base.battle
memory=base.memory
SPECIES={'SNEAKY_GREMLIN','FAT_GREMLIN','MAD_GREMLIN','GREMLIN_WIZARD','ACID_SLIME_S','SPIKE_SLIME_S','SPIKE_SLIME_M','RED_LOUSE','LOOTER'}
IDS={battle.MONSTERS[name]+1:name for name in SPECIES}
DEAD={battle.MONSTERS[name]+1 for name in ('SNEAKY_GREMLIN','ACID_SLIME_S','RED_LOUSE')}
WEAK=battle.STATUS['WEAK']
POISON=battle.STATUS['POISON']

def eligible_board(e,f,mode):
    rows=[r for r in battle.r3.ordinary.rows(f.state.vector) if r[0]]
    if len(rows)<2 or any(r[0] not in IDS for r in rows):return None
    dead=[j for j,r in enumerate(rows) if r[1]==0]
    if len(dead)!=1:return None
    j=dead[0];r=rows[j]
    if (r[0] not in DEAD or r[3] or any(r[k] for k in range(10,52) if k not in (WEAK,POISON))
            or any(r[k]<0 for k in (WEAK,POISON))):return None
    return board(e,f,mode,0,{tuple(IDS[r[0]] for r in rows):j})

def retain_body(frame,slot,body):
    start=993+slot*52
    if frame.state.vector[start:start+52]==body:return frame
    v=list(frame.state.vector);v[start:start+52]=body
    return replace(frame,state=replace(frame.state,vector=tuple(v)))

def install_engine(e):return e

def install(owner):
    pages=decision_pages(owner);e=pages._backing;previous=pages._publish
    opened=None;last=None
    def publish(f):
        nonlocal opened,last
        before=pages._source;prior,opened=opened,None
        visible=last[1] if last and last[0] is before else None
        action=getattr(pages,'_last_action',None);out=previous(f)
        def send(result):
            nonlocal last
            if result is not out:pages._current=result
            last=(f,result)
            return result
        v=f.state.vector
        if f.done or v[5:8]!=(20,9,1):return send(out)
        if f.page==memory.PAGE and before and visible:
            if (out.action_gaps or f.action_gaps or out.policy_mask!=f.supported_actions or any(v[17:22])
                    or type(action) is not int or not 70<=action<75 or visible.action_gaps
                    or visible.policy_mask!=visible.supported_actions or not visible.supported_actions[action]):return send(out)
            j=eligible_board(e,f,2)
            if j is None or before.state.vector[993:1253]!=v[993:1253]:return send(out)
            receipt=memory.eligible(e,before,action,replace(f,page='DELEGATED',supported_actions=(False,)*len(f.supported_actions)))
            if receipt is None or receipt!=getattr(e,'_single_memory',None):return send(out)
            _,hand,pile=receipt
            if {i for i,t in enumerate(out.policy_mask) if t}!=set(range(110,110+len(pile))):return send(out)
            start=993+j*52;body=visible.state.vector[start:start+52]
            if body[:7]!=v[start:start+7]:return send(out)
            opened=(f,j,hand,pile,body)
            return send(retain_body(out,j,body))
        if f.page!='DELEGATED':return send(out)
        if prior and before is prior[0]:
            start,j,hand,pile,body=prior
            if (type(action) is not int or not 110<=action<110+len(pile) or not start.supported_actions[action]
                    or f.engine_steps!=start.engine_steps+1 or start.state.vector[3:10]!=v[3:10]
                    or start.state.vector[993:1253]!=v[993:1253] or eligible_board(e,f,1)!=j
                    or f.action_gaps or f.policy_mask!=f.supported_actions or out.action_gaps not in ((),base.UNKNOWN)):
                return send(out)
            k=action-110;t=pile[k];received=(*t[:4],min(t[4],0),*t[5:])
            if (memory.objects(e._source._env)!=(hand+(received,),pile[:k]+pile[k+1:])
                    or not battle.checked_bindings(f,e._raw,e._source._env,{j},False)):return send(out)
            pages.phase=battle.r3.phase.CLEAR
            return send(retain_body(replace(out,action_gaps=(),supported_actions=f.supported_actions,policy_mask=f.policy_mask),j,body))
        return send(out)
    pages._publish=publish
    return owner
