"""Keep the real parent slot after a physically witnessed split into two original child bodies."""
from dataclasses import replace
from ..registered_boss_threshold import session as threshold
from ..registered_boss_threshold.observer import reader
from ..following_combat.session import decision_pages, RELICS
from ..retail_combat.retained_split import retained_menu
from ...death_family import session as battle

base=threshold.base
ROWS=base.ROWS
POISON=battle.STATUS['POISON']
HOURGLASS=RELICS['MERCURY_HOURGLASS']+1
DOME=RELICS['RUNIC_DOME']+1
ALLOWED={battle.STATUS[n] for n in ('POISON','WEAK','STRENGTH','VULNERABLE','CORPSE_EXPLOSION')}

def install_engine(engine):
    return engine

def birth(previous,frame,action,observation,retained):
    if ((action!=170 and not (action==172 and retained)) or not previous.supported_actions[action] or previous.engine_steps+1!=frame.engine_steps
            or previous.page!='DELEGATED' or frame.page!='DELEGATED'):return None
    old,v=previous.state.vector,frame.state.vector
    if old[3:10]!=v[3:10] or old[:3]!=v[:3] or v[902]!=old[902]+1:return None
    parent=ROWS(old)[0];left,_,right,*_=ROWS(v)
    move,visible,hp,maximum,t,poison=observation
    if ((visible,hp,maximum,t,poison)!=(parent[7],parent[1],parent[2],old[902],parent[POISON])
            or any(parent[i] for i in range(10,52) if i not in ALLOWED) or parent[3]):
        return None
    inherited=int(hp-poison)
    if not 0<inherited<=maximum//2: return None
    if move!='split' and not (move in ('goop','prepare','slam') and hp>maximum//2 and poison):return None
    damage=3 if HOURGLASS in old[32:112:2] else 0
    if not inherited>damage or any(child[1:3]!=(inherited-damage,inherited) for child in (left,right)):
        return None
    intent=parent[7] if DOME in old[32:112:2] else base.SPLIT_INTENT
    return (v[3:6],left[2],right[2]),(base.PARENT,0,maximum,0,1,0,0,intent,0,0,*([0]*42))

def install(owner):
    pages=decision_pages(owner)
    if pages._source is not None or getattr(pages,'_split_family_witness',False):raise ValueError('Fresh battle required')
    prior=pages._publish
    back=pages._backing
    saved=None
    inherited=None
    def publish(frame):
        nonlocal saved,inherited
        previous,sample=pages._source,saved
        saved=None
        result=prior(frame)
        raw=back._raw
        v=frame.state.vector
        if (frame.done or raw is not back._source._current or raw.engine_steps!=frame.engine_steps
                or v[4:9]!=(1,20,9,1,7) or frame.page!='DELEGATED'):
            inherited=None
            return result
        rows=ROWS(v)
        env=back._source._env
        if tuple(r[0] for r in rows)==(base.PARENT,0,0,0,0) and rows[0][6]:
            selected=retained_menu(back,frame) if raw.hand_order.active else None
            saved=(frame,reader().current(env),bool(selected and len(selected[1])==1))
            inherited=None
            return result
        if tuple(r[0] for r in rows)!=(base.CHILDREN[0],base.INVALID,base.CHILDREN[1],0,0):
            inherited=None
            return result
        observed=battle.r3.ordinary.observer().inspect(env)
        if observed['steps']!=frame.engine_steps or not threshold.physical(rows,observed):
            inherited=None
            return result
        action=getattr(pages,'_last_action',None)
        if sample and previous is sample[0]:
            inherited=birth(previous,frame,action,sample[1],sample[2])
        elif inherited and previous is not None:
            inherited=base.split_receipt(previous,frame,inherited,action)
        if not inherited:return result
        values=list(result.state.vector);values[1045:1097]=inherited[1]
        result=replace(result,state=replace(result.state,vector=tuple(values)))
        pages._split_boss_row=inherited
        task=raw.choice_metadata['selection']
        hand=(observed['input']==2 and raw.hand_order.active and task.get('task_name')=='DISCARD'
              and task.get('pick_count')==1 and not task.get('can_pick_zero') and not raw.hand_order.selected)
        if (result.action_gaps==('death_boundary_unknown',) and not frame.action_gaps and frame.policy_mask==frame.supported_actions
                and observed['in_battle'] and observed['undecided'] and not observed['over'] and (observed['input']==1 or hand)
                and not any(observed[k] for k in ('queue','card_queue','end_queued','turn_ended'))
                and battle.checked_bindings(frame,raw,env,{1},hand)):
            result=replace(result,action_gaps=(),policy_mask=frame.policy_mask,supported_actions=frame.supported_actions)
            pages.phase=battle.r3.phase.CLEAR
        pages._current=result
        return result
    pages._publish=publish
    pages._split_family_witness=True
    return owner
