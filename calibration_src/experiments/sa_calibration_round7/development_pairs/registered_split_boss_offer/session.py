"""Reopen the four physical Power Potion choices after a witnessed full Slime Boss split."""
from dataclasses import replace
from ...combat_rewards import split_boss as boss
from ...death_family import session as battle
from ...nested_offers import session as offers
from ..following_combat.session import decision_pages
from ..registered_boss_threshold.session import physical
RIGHTS={110,111,112,177}

def compatible(before,f,r,raw,observation,receipt,a,e):
    if (not before or not receipt or a not in (70,71) or before.done or f.done or before.page!='DELEGATED' or f.page!='DELEGATED' or
        f.engine_steps!=before.engine_steps+1 or f.engine_steps!=raw.engine_steps or raw is not e._source._current or
        f.state.vector[4:9]!=(1,20,9,1,7) or r.action_gaps!=('death_boundary_unknown',) or any(r.supported_actions)):return False
    b,v=before.state.vector,f.state.vector
    if (b[16]!=2 or sum(bool(x) for x in b[17:22])!=1 or offers.POT.get(b[17+a-70])!='POWER_POTION' or any(v[17:22]) or
        not offers.potion_offer(before,a,f,raw,e._source._backend) or not offers.available(e,f,'POWER')):return False
    rows=boss.ROWS(v);identity,body=receipt
    if (v[993:1253]!=b[993:1253] or tuple(x[0] for x in rows)!=(boss.CHILDREN[0],boss.INVALID,boss.CHILDREN[1],0,0) or
        identity!=(v[3:6],rows[0][2],rows[2][2]) or body[:7]!=(boss.PARENT,0,body[2],0,1,0,0) or not body[2]>0 or any(body[10:])):return False
    if (not physical(rows,observation) or observation['steps']!=f.engine_steps or not observation['in_battle'] or
        not observation['undecided'] or observation['over'] or observation['input']!=2 or
        any(observation[k] for k in ('queue','card_queue','end_queued','turn_ended'))):return False
    return not f.action_gaps and f.policy_mask==f.supported_actions and {j for j,v in enumerate(f.supported_actions) if v}==RIGHTS

def install_engine(e):return e
def install(owner):
    pages=decision_pages(owner);old=pages._publish;e=pages._backing
    def publish(f):
        before=pages._source;previous=getattr(pages,'_split_boss_row',None);raw=e._raw;a=getattr(pages,'_last_action',None)
        r=old(f)
        if not previous or a not in (70,71) or not before or f.done or f.state.vector[4:9]!=(1,20,9,1,7) or r.action_gaps!=('death_boundary_unknown',):return r
        witness=battle.r3.ordinary.observer().inspect(e._source._env)
        if not compatible(before,f,r,raw,witness,previous,a,e):return r
        v=list(r.state.vector);v[1045:1097]=previous[1]
        pages.phase=battle.r3.phase.CLEAR;pages._split_boss_row=previous
        pages._current=replace(r,state=replace(r.state,vector=tuple(v)),supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        pages._split_offer_proof=(before,f,r,raw,witness,previous,a)
        return pages._current
    pages._publish=publish
    return owner
