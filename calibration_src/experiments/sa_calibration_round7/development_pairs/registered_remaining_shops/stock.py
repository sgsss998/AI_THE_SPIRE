"""Buy Happy Flower or Bottled Flame with a spent Maw Bank and bind the exact permanent attack."""
from dataclasses import replace
from functools import lru_cache
from tempfile import TemporaryDirectory
from experiments.public_shop.session import with_rows
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.canonical_choices import ActionBinding
from silent_env.runtime import StaleFrameError
from silent_env.policy_actions import POLICY_VERSION
from ..registered_shop_acquisitions import instant,gift_purchase
from ...late_shops.remaining_goods import session as bottle
from .source import HERE

FLOWER,FLAME=map(instant.K,('HAPPY_FLOWER','BOTTLED_FLAME'))
PAYER={instant.K(n) for n in ('RING_OF_THE_SNAKE','MAW_BANK','HORN_CLEAT')}
BUY='original_flower_or_flame'
PICK='paid_bottled_attack'
paid_bottle=bind(bottle.purchase,PAID=PAYER)
@lru_cache
def kernel():
    with TemporaryDirectory() as temp:return instant.build(temp,HERE/'StoreFlame.cpp','_r7_store_flame_payment')

def plan(e,f,v,slot):
    env=e._source._env;r=instant.store.row_at(v,slot);item=int(r[1])
    if (r[0]!=2 or item not in (FLOWER,FLAME) or set(dict(instant.store.stock.relics(v)))!=PAYER or
        not (0<r[3]<=v[2]) or v[16:19]!=(2,0,0) or instant.payment.bank(env)):return None
    deck=bottle.observer().deck(env)
    targets=tuple(j for j,c in reversed(tuple(enumerate(deck))) if bottle.CARD_TYPES[str(c[0]-1)]=='ATTACK' and not c[3]) if item==FLAME else ()
    if item==FLAME and not 1<=len(targets)<=60:return None
    words,pitch=e._courier_reward_process.state(env);prior=instant.supplies.reader().snapshot(env)
    if words is None or len(words)!=2 or tuple(prior['math'][1:])!=tuple(words):return None
    q=(f.engine_steps,slot,item-1,int(r[3]),*words,pitch,len(targets))
    trial=env.clone();kernel().pay(trial,*q)
    if not trial.is_valid(81+slot) or not trial.step(81+slot):return None
    w=tuple(trial.observe());a,b,n=gift_purchase.presentation(words,pitch,len(targets));expected=dict(prior,math=(prior['math'][0]+n,a,b))
    if instant.supplies.reader().snapshot(trial)!=expected or instant.payment.bank(trial):return None
    if item==FLAME:
        if not paid_bottle(v,w,slot) or tuple(pos for pos,i in bottle.grid(trial,FLAME))!=targets:return None
    else:
        rack=list(instant.store.stock.stock(v));rack[slot]=(0,)*5
        if (w[:23]!=(*v[:2],v[2]-r[3],*v[3:23]) or instant.store.stock.deck(w)!=instant.store.stock.deck(v) or
                instant.store.stock.relics(w)!=instant.store.stock.relics(v)+((FLOWER,1),) or instant.store.stock.stock(w)!=tuple(rack)):return None
    return q,targets,expected

def install(e):
    if getattr(e,'_two_shop_relics',False):return e
    e._two_shop_relics=True;inner,src=e._inner,e._source
    prior_capture,prior_shelf,prior_step=src._capture,inner._shelf,inner.step
    pending=None
    def capture():
        f=prior_capture()
        if not pending or f.raw_base[5:10]!=(20,4,0,1,0):return f
        slots=bottle.grid(src._env,FLAME);choices=f.choice_metadata['choices']
        if tuple(pos for pos,i in slots)!=pending[0] or f.packet_sha256!=f.choice_metadata['packet_sha256'] or len(choices)!=len(slots):return f
        deck=bottle.observer().deck(src._env);bound=list(f.bindings)
        for pos,i in slots:
            row=choices[i];eid=81+i
            if (row['slot']!=i or row['sim_action']!=eid or not row['described'] or not row['legal'] or not f.backend_mask[eid]
                    or row['kind_name']!='CARD' or row['parameters'][:2]!=deck[pos][:2] or row['source_ref']['container']!='gc.info.toSelectCards.public_grid'):return f
            old=[b for b in bound if b.simulator_id==eid]
            if old and (len(old)!=1 or old[0].policy_id!=110+i):return f
            if not old:bound.append(ActionBinding(110+i,eid,PICK,i))
        src._current=replace(f,bindings=tuple(bound));return src._current
    def shelf():
        f=prior_shelf()
        if f.page!='SHOP_SCREEN' or f.action_gaps!=(instant.store.stock.GAP,):return f
        raw=src._current;v=inner._parent.state.vector
        if raw.engine_steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']:return f
        offers=instant.store.shop_rows(v);rights=instant.store.rights(v,offers)
        if not rights:return f
        for j,(slot,r) in enumerate(offers):
            aid=110+j;eid=81+slot
            if not r[5] or r[0]!=2 or r[1] not in (FLOWER,FLAME) or aid in inner._commands or not raw.backend_mask[eid]:continue
            desc=raw.choice_metadata['choices'][slot]
            if (not desc['legal'] or not desc['described'] or desc['parameters']!=r[1:5] or desc['sim_action']!=eid or
                not any(b.operation=='shop_internal_slot' and (b.choice_row,b.simulator_id)==(slot,eid) for b in raw.bindings)):continue
            proof=plan(e,f,v,slot)
            if proof:inner._commands[aid]=(BUY,slot,proof)
        bits=tuple(i in inner._commands for i in range(len(f.supported_actions)));complete=set(inner._commands)==rights
        inner._current=replace(f,supported_actions=bits,policy_mask=bits if complete else None,action_gaps=() if complete else f.action_gaps)
        return inner._current
    def step(a,*,frame_id,action_version):
        nonlocal pending
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,instant.Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0] not in (BUY,PICK):return prior_step(a,frame_id=frame_id,action_version=action_version)
            f=inner._current;v=inner._parent.state.vector
            if not f or f.frame_id!=frame_id or inner._parent is not inner.delegate._current:raise StaleFrameError('Expired merchant selection')
            instant.store.check(action_version==POLICY_VERSION,'Unexpected merchant commands');inner.delegate._provider.peek()
            if op[0]==PICK:
                _,pos,i=op;targets,poststock=pending;slots=bottle.grid(src._env,FLAME)
                assert (pos,i) in slots and tuple(j for j,k in slots)==targets
                want=list(bottle.observer().deck(src._env));want[pos]=(*want[pos][:3],True)
                reply=inner._execute(i);pending=None;w=reply.state.vector
                assert w[:3]==v[:3] and w[6]==8 and w[16:23]==v[16:23] and bottle.observer().deck(src._env)==want
                assert instant.store.stock.relics(w)==instant.store.stock.relics(v) and instant.store.stock.stock(w)==poststock
                return inner._shelf()
            _,slot,proof=op;q,targets,streams=proof
            if plan(e,f,v,slot)!=proof:raise StaleFrameError('The purchase price, deck or random stream changed')
            rack=list(instant.store.stock.stock(v));rack[slot]=(0,)*5
            if targets:pending=targets,tuple(rack)
            kernel().pay(src._env,*q);reply=inner._execute(slot)
            assert instant.supplies.reader().snapshot(src._env)==streams and not instant.payment.bank(src._env) and reply.state.vector[2]==v[2]-q[3]
            if not targets:return inner._shelf()
            slots=bottle.grid(src._env,FLAME);assert tuple(pos for pos,i in slots)==targets
            assert all(any(b.simulator_id==81+i and b.policy_id==110+i for b in src._current.bindings) for pos,i in slots)
            rows=[instant.store.row_at(reply.state.vector,i) for pos,i in slots]
            panel=inner._publish(bottle.PAGE,with_rows(reply.state.vector,rows,[203+pos for pos,i in slots]),{110+j:(PICK,pos,i) for j,(pos,i) in enumerate(slots)})
            inner._current=replace(panel,policy_mask=panel.supported_actions,action_gaps=())
            return inner._current
    src._capture,inner._shelf,inner.step=capture,shelf,step
    return e

project=bottle.project
