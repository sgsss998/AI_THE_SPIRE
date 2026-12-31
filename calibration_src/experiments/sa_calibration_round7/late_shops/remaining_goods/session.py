"""Physical merchant bottles, new potion slots and original curse counters."""
from dataclasses import replace
from numbers import Integral

from experiments.action193_grid.session import witness
from experiments.public_shop.session import with_rows
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.wing_removal_640.session import observer,current_deck
from silent_env.canonical_choices import ActionBinding
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError

from ...shop_extra.session import BOTTLES,CARD_TYPES
from .. import session as stock
from ..price_rules.session import PAID

RID=stock.stock.relic_id
BELT,OMAMORI=RID('POTION_BELT'),RID('OMAMORI')
BOTTLE={RID(k):(t,n) for k,t,n in (('BOTTLED_FLAME','ATTACK',0),('BOTTLED_LIGHTNING','SKILL',1),('BOTTLED_TORNADO','POWER',2))}
PAGE='SHOP_BOTTLE_CARD'

def paid(v,w,slot):
    row=stock.row_at(v,slot)
    held=stock.stock.relics(v)
    if (row[0]!=2 or row[1] not in (BELT,OMAMORI) or row[1] in dict(held) or not set(dict(held))<=PAID
        or len(held)>=40 or not 0<row[3]<=v[2]):return False
    if row[1]==BELT:return stock.stock.bought(v,w,slot)
    before=stock.stock.stock(v)
    return (w[:3]==(v[0],v[1],v[2]-row[3]) and w[3:23]==v[3:23] and stock.stock.deck(w)==stock.stock.deck(v)
        and stock.stock.relics(w)==held+((OMAMORI,3),) and stock.stock.stock(w)==before[:slot]+((0,)*5,)+before[slot+1:])

def grid(env,item):
    w=witness().describe(env);cards=observer().deck(env)
    choices=[j for j,c in enumerate(cards) if CARD_TYPES[str(c[0]-1)]==BOTTLE[item][0] and not c[3]]
    if (not 1<=len(choices)<=60 or not w['active'] or w['task']!=7 or w['steps']!=env.steps or
        w['selected'] or w['required']!=1 or len(w['rows'])!=len(choices)):return ()
    found=[]
    for i,(cid,up,j) in enumerate(w['rows']):
        if j not in choices or cards[j][:2]!=(cid+1,up):return ()
        found.append((j,i))
    return tuple(sorted(found,reverse=True)) if sorted(j for j,i in found)==choices else ()

def purchase(v,w,slot):
    ref=stock.row_at(v,slot);item=int(ref[1]);held=stock.stock.relics(v)
    return (ref[0]==2 and item in BOTTLE and set(dict(held))<=PAID and not set(dict(held))&BOTTLES and len(held)<40
        and 0<ref[3]<=v[2] and w[:3]==(v[0],v[1],v[2]-ref[3]) and w[3:6]==v[3:6] and w[5:10]==(20,4,0,1,0)
        and w[16:23]==v[16:23] and w[26:29]==(7,1,0) and stock.stock.deck(w)==stock.stock.deck(v)
        and stock.stock.relics(w)==held+((item,0),))

def install(engine):
    bind(stock.install,PASSIVE={BELT,OMAMORI},settlement=paid,OP='r7_spent_on_belt_or_charges')(engine)
    inner,src=engine._inner,engine._source
    previous_capture,previous_shelf,previous_step=src._capture,inner._shelf,inner.step
    pending=None
    def capture():
        f=previous_capture()
        if not pending or f.raw_base[5:10]!=(20,4,0,1,0) or f.packet_sha256!=f.choice_metadata['packet_sha256']:return f
        item,_,_=pending
        slots=grid(src._env,item);rows=f.choice_metadata['choices']
        if not slots or len(rows)!=len(slots):return f
        cards=observer().deck(src._env)
        for j,i in slots:
            d=rows[i]
            if (d['slot']!=i or d['sim_action']!=81+i or d['kind_name']!='CARD' or not d['described'] or not d['legal']
                or not f.backend_mask[81+i] or d['parameters'][:2]!=cards[j][:2] or d['source_ref']['container']!='gc.info.toSelectCards.public_grid'):return f
        bindings=list(f.bindings)
        for j,i in slots:
            existing=[b for b in bindings if b.simulator_id==81+i]
            if existing:
                if len(existing)!=1 or existing[0].policy_id!=110+i:return f
            else:bindings.append(ActionBinding(110+i,81+i,'shop_permanent_bottle',i))
        src._current=replace(f,bindings=tuple(bindings))
        return src._current
    def grid_frame():
        item,_,_=pending;v=inner._parent.state.vector;slots=grid(src._env,item)
        stock.check(slots and all(any(b.policy_id==110+i and b.simulator_id==81+i for b in src._current.bindings) for j,i in slots),
                    'Physical permanent bottle selections changed')
        choices=[stock.row_at(v,i) for j,i in slots]
        cmd={110+n:('r7_bottle_card',j,i) for n,(j,i) in enumerate(slots)}
        for n,p in enumerate(v[17:17+int(v[16])]):
            if p and any(b.policy_id==105+n and b.simulator_id==75+n for b in src._current.bindings):
                cmd[105+n]=('r7_bottle_discard',n)
        f=inner._publish(PAGE,with_rows(v,choices,[203+j for j,i in slots]),cmd)
        rights={110+n for n in range(len(slots))}
        for n,p in enumerate(v[17:17+int(v[16])]):
            if p:rights.add(105+n)
            if p in stock.stock.OUTSIDE:rights.add(70+n)
        if set(cmd)==rights:inner._current=replace(f,policy_mask=f.supported_actions,action_gaps=())
        return inner._current
    def shelf():
        f=previous_shelf();v=inner._parent.state.vector;r=src._current
        if f.page!='SHOP_SCREEN' or f.action_gaps!=(stock.stock.GAP,) or r.engine_steps!=f.engine_steps or r.packet_sha256!=r.choice_metadata['packet_sha256']:return f
        rows=stock.shop_rows(v);rights=stock.rights(v,rows)
        if not rights:return f
        for n,(slot,offer) in enumerate(rows):
            aid,eid,item=110+n,81+slot,int(offer[1])
            if not offer[5] or offer[0]!=2 or item not in BOTTLE or aid in inner._commands or not r.backend_mask[eid]:continue
            d=r.choice_metadata['choices'][slot]
            if not (d['legal'] and d['described'] and d['slot']==slot and d['sim_action']==eid and d['parameters']==offer[1:5] and
                d['source_ref']['container']=='displayed_shop_slots' and any(b.operation=='shop_internal_slot' and (b.choice_row,b.simulator_id)==(slot,eid) for b in r.bindings)):continue
            trial=src._env.clone()
            if not trial.is_valid(eid) or not trial.step(eid) or not purchase(v,tuple(trial.observe()),slot) or not grid(trial,item):continue
            inner._commands[aid]=('r7_shop_physical_bottle',item,slot)
        mask=tuple(a in inner._commands for a in range(len(f.supported_actions)));complete=set(inner._commands)==rights
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return inner._current
    def step(a,*,frame_id,action_version):
        nonlocal pending
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0] not in ('r7_shop_physical_bottle','r7_bottle_card','r7_bottle_discard'):
                return previous_step(a,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('Bottle choice expired')
            stock.check(action_version==POLICY_VERSION,'Expected current merchant action version')
            inner.delegate._provider.peek();v=inner._parent.state.vector
            if op[0]=='r7_shop_physical_bottle':
                pending=(op[1],op[2],stock.stock.stock(v))
                try:
                    w=inner._execute(op[2]).state.vector;stock.check(purchase(v,w,op[2]),'Incorrect bottle receipt')
                    return grid_frame()
                except Exception:
                    pending=None
                    raise
            if op[0]=='r7_bottle_discard':
                prev=inner._parent;inner._current=None
                inner._parent=inner.delegate.step(a,frame_id=prev.frame_id,action_version=prev.action_version)
                w=inner._parent.state.vector;belt=list(v[17:22]);belt[op[1]]=0
                stock.check(w[:17]==v[:17] and w[17:22]==tuple(belt) and w[22:]==v[22:],'Discard altered bottle targets')
                return grid_frame()
            _,pos,index=op;item,slot,prior=pending;cards=list(observer().deck(src._env));want=list(cards)
            want[pos]=(*cards[pos][:3],True)
            w=inner._execute(index).state.vector
            stock.check(w[5:10]==(20,8,0,1,0) and w[:3]==v[:3] and w[16:23]==v[16:23] and stock.stock.relics(w)==stock.stock.relics(v) and
                stock.stock.stock(w)==prior[:slot]+((0,)*5,)+prior[slot+1:] and observer().deck(src._env)==want,'Wrong card bottled or incorrect merchant stock')
            pending=None
            return inner._shelf()
    src._capture,inner._shelf,inner.step=capture,shelf,step
    return engine

def project(frame,engine):
    f=stock.project(frame,engine);v=f.state.vector
    items=set(v[32:112:2])&BOTTLES
    if len(items)!=1:return f
    item=next(iter(items));cards=current_deck(engine)
    if len(cards)!=v[22] or any(c[:2]!=v[706+j*2:708+j*2] for j,c in enumerate(cards)):return f
    slots=[j for j,c in enumerate(cards) if c[3]];inner=engine._inner._current
    if len(slots)==1 and CARD_TYPES[str(cards[slots[0]][0]-1)]==BOTTLE[item][0]:
        result=[2,0,0,0];result[1+BOTTLE[item][1]]=slots[0]+1
        f=replace(f,state=replace(f.state,vector=v[:3114]+tuple(result)+v[3118:]))
    if f.page==PAGE and inner and inner.page==PAGE and inner.engine_steps==f.engine_steps and inner.policy_mask is not None and not set(f.action_gaps)-{stock.stock.GAP}:
        if f.supported_actions[:len(inner.supported_actions)]==inner.supported_actions and not any(f.supported_actions[len(inner.supported_actions):]):
            return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
