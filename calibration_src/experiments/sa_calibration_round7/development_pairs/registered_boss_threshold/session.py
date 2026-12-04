"""Publish a split only after observing the original parent move and both surviving physical targets."""
from dataclasses import replace
from ...combat_rewards import split_boss as base
from ...death_family import session as ordinary
from .observer import reader

POISON=ordinary.STATUS['POISON']

def birth(before,after,action,seen,world):
    if before is None or seen is None or seen[0] is not before:
        return None
    row=base.ROWS(before.state.vector)[0]
    move,intent,hp,max_hp,turn,poison=seen[1]
    if ((intent,hp,max_hp,poison)!=(row[7],row[1],row[2],row[POISON]) or
            turn!=before.state.vector[902] or row[3] or any(row[i] for i in range(10,52) if i!=POISON)):
        return None
    if move=='split' and not poison and world['has_specimen']:
        return base.split_receipt(before,after,None,action)
    if not (move=='prepare' and not world['has_specimen'] and hp>max_hp//2 and 0<hp-poison<=max_hp//2):
        return None
    # The original poison tick updates the move to SPLIT before SlimeBoss.takeTurn.
    v=list(before.state.vector)
    v[994]=hp-poison
    ticked=replace(before,state=replace(before.state,vector=tuple(v)))
    return base.split_receipt(ticked,after,None,action)

def physical(rows,w):
    actors=w['rows']
    return (w['physical_order']==[0,-1,2] and w['alive']==2 and
            [m['id'] for m in actors]==['SPIKE_SLIME_L','INVALID = 0','ACID_SLIME_L'] and
            [m['targetable'] for m in actors]==[True,False,True] and
            all((m['hp'],m['max'],m['block'])==r[1:4] and
                not any(m[k] for k in ('half_dead','escaping','will_escape')) for m,r in zip(actors,rows)))

def attach(owner,engine):
    node=owner
    while not isinstance(node,ordinary.r3.TransitionSession):
        node=next((v for k,v in vars(node).items() if k in ('delegate','base','owner','_owner')),None)
        if node is None:raise ordinary.r3.InterfaceMismatch('Missing physical battle adapter')
    pages=node.pages
    if pages._backing is not engine:
        raise ordinary.r3.InterfaceMismatch('Threshold observer and session use different engines')
    if pages._source is not None or hasattr(pages,'_threshold_observed'):
        raise ordinary.r3.InterfaceMismatch('Attach threshold observation once before reset')
    pages._threshold_observed=True
    previous=pages._publish
    seen=None
    inherited=None
    def publish(f):
        nonlocal seen,inherited
        prev=pages._source
        result=previous(f)
        current=pages._backing
        raw=current._source._current
        obs=seen
        seen=None
        if (raw is not current._raw or raw.engine_steps!=f.engine_steps or f.done or f.page!='DELEGATED'
                or f.state.vector[6:8]!=(9,1) or f.state.vector[993:1253]!=raw.raw_base[993:1253]):
            inherited=None
            return result
        rows=base.ROWS(f.state.vector)
        env=current._source._env
        if rows[0][0]==base.PARENT and rows[0][6] and not any(r[0] for r in rows[1:]):
            seen=(f,reader().current(env))
            inherited=None
            return result
        if (prev is None or tuple(r[0] for r in rows)!=(base.CHILDREN[0],base.INVALID,base.CHILDREN[1],0,0)):
            inherited=None
            return result
        w=ordinary.r3.ordinary.observer().inspect(env)
        if w['steps']!=f.engine_steps or not physical(rows,w):
            inherited=None
            return result
        action=getattr(pages,'_last_action',None)
        receipt=birth(prev,f,action,obs,w)
        if receipt is None and inherited is not None:
            receipt=base.split_receipt(prev,f,inherited,action)
        inherited=receipt
        if receipt is None:
            return result
        values=list(result.state.vector)
        values[1045:1097]=receipt[1]
        result=replace(result,state=replace(result.state,vector=tuple(values)))
        pages._split_boss_row=receipt
        if (w['in_battle'] and w['undecided'] and not w['over'] and w['input']==1 and
                not any(w[k] for k in ('queue','card_queue','end_queued','turn_ended','has_horn')) and
                f.policy_mask==f.supported_actions and not f.action_gaps and
                ordinary.checked_bindings(f,raw,env,{1},False)):
            pages.phase=ordinary.r3.phase.CLEAR
            result=replace(result,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        pages._current=result
        return result
    pages._publish=publish
    return owner
