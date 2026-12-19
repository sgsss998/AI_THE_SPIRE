"""Expose affordable green shop cards only when physical choice and complete settlement agree."""
from dataclasses import replace
from numbers import Integral
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError
from ..prediction.predict import predict
from ..colored.survey import GAME_DATA,FACES
from ..colored.replay import kernel
from ..supplies import session as supplies
from ....shop_orrery.kernel import reader as card_reader
from ....shop_range.followup.effects import Sequence
from ...egg_shelves.session import EGGS,FISH,face
from ...payment.session import PAID,B,ECTO,BLOODY
from ....event_results.session import TYPES
from .process import Process
store=supplies.store
OP='r7_courier_character_card'
COURIER=supplies.COURIER
MEMBER=supplies.MEMBER

def expect(env,backend,v,slot,tracker):
    row=store.row_at(v,slot);words,play=tracker.state(env);held=set(dict(store.stock.relics(v)))
    if (not 0<=slot<5 or row[0]!=1 or not 0<row[3]<=v[2] or words is None or COURIER not in held or
        not held<=PAID|{COURIER} or B in held or not 0<v[22]<60 or FISH in held and BLOODY in held):return None
    old_id=backend.CARD_IDS[int(row[1])-1]
    original=FACES.get(old_id)
    if not original:return None
    raw=supplies.reader().snapshot(env);card=card_reader().random_state(env);m=raw['merchant']
    math=Sequence((*words,0))
    if play:math.next()
    src=dict(GAME_DATA,bought=[*original,int(row[3])],gold=int(v[2]),bias=card[3],game_card_rng=card[:3],
             merchant_rng=(m[1],m[2],m[0]),global_rng=(math.a,math.b))
    answer=predict(src)
    candidates=next([c for c in group if c[1]==original[1]] for group in GAME_DATA['pool'].values() if any(c[0]==answer['item'] for c in group))
    math.integer(len(candidates))
    expected_math=(raw['math'][0]+math.calls,math.a,math.b)
    if MEMBER in held:answer['price']//=2
    answer['settled_gold']=answer['gold']+(9 if FISH in held and ECTO not in held else 0)
    return dict(words=words,sound=play,previous=raw,wanted=answer,old_id=old_id,expected_math=expected_math)

def validated(backend,v,w,slot,info,env):
    source=info['wanted'];raw=supplies.reader().snapshot(env);was=info['previous']
    if tuple(raw['math'])!=info['expected_math']:return False
    for k in was:
        if k not in ('card','merchant','math') and was[k]!=raw[k]:return False
    for name,key in [('card','game'),('merchant','merchant')]:
        calls,a,b=raw[name]
        if [a,b,calls]!=source[key]:return False
    old=store.stock.stock(v);new=store.stock.stock(w);r=new[slot];held=set(dict(store.stock.relics(v)));types={EGGS[h] for h in held&EGGS.keys()}
    if not r[0]==1 or not 0<r[1]<=len(backend.CARD_IDS):return False
    return (backend.CARD_IDS[int(r[1])-1]==source['item'] and r[3]==source['price'] and r[2]==int(TYPES[str(int(r[1])-1)] in types) and
            old[:slot]+old[slot+1:]==new[:slot]+new[slot+1:] and w[:3]==(v[0],v[1],source['settled_gold']) and
            w[3:22]==v[3:22] and store.stock.relics(v)==store.stock.relics(w) and store.stock.deck(w)==store.stock.deck(v)+(face(old[slot],types),))

def install(engine,tracker):
    inner=engine._inner;src=engine._source
    previous_shelf,previous_step=inner._shelf,inner.step
    def shelf():
        f=previous_shelf();v=inner._parent.state.vector;raw=src._current
        if (f.page!='SHOP_SCREEN' or f.action_gaps!=(store.stock.GAP,) or COURIER not in dict(store.stock.relics(v)) or
            raw.engine_steps!=f.engine_steps or src._env.steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):return f
        rows=store.shop_rows(v);rights=store.rights(v,rows)
        if not rights:return f
        tracker.match(src._env,v,src._backend)
        physical={(b.choice_row,b.simulator_id) for b in raw.bindings if b.operation=='shop_internal_slot'}
        for j,(slot,row) in enumerate(rows):
            aid,eid=110+j,81+slot
            if aid in inner._commands or not 0<=slot<5 or row[0]!=1 or not row[5] or (slot,eid) not in physical or not raw.backend_mask[eid]:continue
            d=raw.choice_metadata['choices'][slot]
            if (not d['legal'] or not d['described'] or d['slot']!=slot or d['sim_action']!=eid or d['source_ref']['container']!='displayed_shop_slots' or row[:5]!=(d['kind'],*d['parameters'])):continue
            q=expect(src._env,src._backend,v,slot,tracker)
            if not q:continue
            t=src._env.clone();kernel().apply(t,slot,int(row[1])-1,int(row[3]),*q['words'],q['sound'])
            if t.is_valid(eid) and t.step(eid) and validated(src._backend,v,tuple(t.observe()),slot,q,t):inner._commands[aid]=(OP,slot)
        mask=tuple(a in inner._commands for a in range(len(f.supported_actions)));complete=rights==set(inner._commands)
        inner._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=() if complete else f.action_gaps)
        return inner._current
    def execute(a,*,frame_id,action_version):
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0]!=OP:return previous_step(a,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or inner.delegate._current is not inner._parent:raise StaleFrameError('Courier shelf changed')
            store.check(action_version==POLICY_VERSION,'Incorrect Courier action version');inner.delegate._provider.peek()
            v=inner._parent.state.vector;slot=op[1];row=store.row_at(v,slot);q=expect(src._env,src._backend,v,slot,tracker)
            store.check(q and src._env.is_valid(81+slot),'Courier source, item or price expired')
            kernel().apply(src._env,slot,int(row[1])-1,int(row[3]),*q['words'],q['sound'])
            post=inner._execute(slot)
            store.check(post.engine_steps==f.engine_steps+1 and validated(src._backend,v,post.state.vector,slot,q,src._env),'Courier purchase settlement failed')
            tracker.record['purchases'].append(dict(step=f.engine_steps,physical_slot=slot,before_words=list(q['words']),purchase_pitch_advanced=q['sound'],
                    bought=q['old_id'],price=int(row[3]),replacement=q['wanted']['item'],new_price=q['wanted']['price'],settled_gold=q['wanted']['settled_gold']))
            tracker.aligned=None
            return inner._shelf()
    inner._shelf=shelf;inner.step=execute
    return engine
