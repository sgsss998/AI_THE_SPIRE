"""Publish Cursed Key treasure rows only after checking the curse draw and all opening side effects."""
from dataclasses import replace
from types import MethodType
from experiments.reward_ui_adapter.adapter import Unsupported, require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.canonical_choices import ActionBinding
from ...development_rewards.encounters import chests
from ...event_results import session as game
from ...late_shops.remaining_goods import session as merchant
from ...reward_carry import session as carry,tornado
from ...linked_loot import bottle
from ...treasure_claims import session as base
from ..reward_cohort import session as rewards
from ..reward_recheck import chest_gold

CURSED=carry.CURSED
WARD,FISH,ECTO=(game.relic_id(k) for k in ('OMAMORI','CERAMIC_FISH','ECTOPLASM'))
FLAME,LIGHT=(game.relic_id(k) for k in ('BOTTLED_FLAME','BOTTLED_LIGHTNING'))
PAGES={FLAME:'CHEST_BOTTLE_ATTACK',LIGHT:'CHEST_BOTTLE_SKILL'}

def confirms(before,after,start,end,names):
    v,w=before.state.vector,after.state.vector
    if (before.done or after.done or after.engine_steps!=before.engine_steps+1 or v[5:10]!=(20,6,0,6,0)
            or w[5:10]!=(20,2,0,6,0) or CURSED not in dict(game.relics(v)) or v[22]>=96):
        return False
    held=dict(game.relics(v));tmp=list(v);deck=game.deck(v);rand=carry.Sequence(start)
    curse=carry.pool()[rand.integer(len(carry.pool()))]
    if tuple(end)!=rand.state():return False
    if held.get(WARD,0)>1:
        idx=next(i for i in range(32,112,2) if v[i]==WARD)
        tmp[idx+1]-=1
    else:
        wire=names.index(curse)+1
        deck=deck+((wire,0),)
        tmp[22]+=1
        if FISH in held:
            if ECTO in held:return False
            tmp[2]+=9
    if game.deck(w)!=deck or w[22]!=len(deck):return False
    tmp[706:898]=w[706:898]
    return base.opened(replace(before,state=replace(before.state,vector=tuple(tmp))),after)

def acquisition(v,w,op,item,rng,end):
    if op=='relic' and item==chest_gold.BELT:
        return chest_gold.receipt(v,w,op,item,rng,end)
    return rewards.receipt(v,w,op,item,rng,end)

class Ordinary(chests.Chest):
    _publish=bind(chests.Chest._publish,receipt=acquisition)
    step=bind(chests.Chest.step,receipt=acquisition)

class CursedBottle(tornado.Tornado):
    def __init__(self,provider,core,item):
        self.item=item
        geometry=lambda env:merchant.grid(env,item)
        parts=dict(R=item,PAGE=PAGES[item],grid=geometry)
        self._publish=MethodType(bind(tornado.Tornado._publish,**parts),self)
        self.step=MethodType(bind(tornado.Tornado.step,**parts),self)
        bind(tornado.Tornado.__init__,R=item)(self,provider,core)

def install_grid(engine):
    source=engine._source;previous=source._capture
    def capture():
        result=previous();v=result.raw_base
        if (v[5:10]!=(20,4,0,6,0) or v[26:29]!=(7,1,0) or CURSED not in v[32:112:2]
                or result.packet_sha256!=result.choice_metadata['packet_sha256']):
            return result
        held=set(v[32:112:2]) & merchant.BOTTLES
        if len(held)!=1 or next(iter(held)) not in PAGES:return result
        item=next(iter(held));slots=merchant.grid(source._env,item);raw=result.choice_metadata['choices']
        if not slots or len(raw)!=len(slots):return result
        cards=bottle.observer().deck(source._env)
        for j,i in slots:
            d=raw[i]
            if (not d['described'] or not d['legal'] or not result.backend_mask[81+i] or d['slot']!=i
                    or d['sim_action']!=81+i or d['kind_name']!='CARD' or d['parameters'][:2]!=cards[j][:2]
                    or d['source_ref']['container']!='gc.info.toSelectCards.public_grid'):return result
        known={b.simulator_id:b.policy_id for b in result.bindings if 81<=b.simulator_id<=144}
        if any(known.get(81+i,110+i)!=110+i for j,i in slots):return result
        source._tornado_slots=slots
        more=tuple(ActionBinding(110+i,81+i,'closed_chest_bottle_card',i) for j,i in slots if 81+i not in known)
        source._current=replace(result,bindings=result.bindings+more)
        return source._current
    source._capture=capture
    shell=engine._inner;sync=shell._sync
    def synced(parent):
        result=sync(parent)
        if (parent.page in PAGES.values() and result.page=='GRID_UNVERIFIED' and shell._page is None
                and shell.delegate._current is parent and result.engine_steps==parent.engine_steps):
            shell._current=replace(result,page=parent.page,supported_actions=parent.supported_actions,
                                   policy_mask=parent.policy_mask,action_gaps=parent.action_gaps)
            return shell._current
        return result
    shell._sync=synced

def install(engine):
    if getattr(engine,'_cursed_key_chests',False):return engine
    engine._cursed_key_chests=True
    install_grid(engine)
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        before=owner._prior;previous=owner._reward;f=old(source);v=source.state.vector
        if isinstance(previous,CursedBottle) and previous.active and previous.selecting and owner._provider.peek()==previous.p:
            view=previous.frame().policy
            if v[6:10]!=(4,0,6,0):return f
            cells=list(f.state.vector);cells[:1761]=view.base1761;owner._reward=previous
            owner._current=replace(f,page=PAGES[previous.item],state=replace(f.state,vector=tuple(cells)),
                supported_actions=view.mask189,policy_mask=view.mask189 if not view.unknown_actions else None,
                action_gaps=('unverified_belt_on_bottle_grid',) if view.unknown_actions else ())
            return owner._current
        if v[5:10]==(20,6,0,6,0) and CURSED in v[32:112:2]:
            owner._cursed_key_start=source.engine_steps,tuple(carry.reader().random_state(engine._source._env)[:3])
        start=getattr(owner,'_cursed_key_start',None)
        if (not before or f.page!='REWARD_UNVERIFIED' or owner._reward is not None or not start
                or start[0]!=before.engine_steps or v[6:10]!=(2,0,6,0)):return f
        end=carry.reader().random_state(engine._source._env)[:3]
        if not confirms(before,source,start[1],end,list(engine._source._backend.CARD_IDS)):return f
        try:
            rows=chests.physical(owner._provider,owner._provider.peek())
            item,=[n for k,n in rows if k==2]
            reward=(CursedBottle(owner._provider,owner._delegate,item) if item in PAGES
                    else Ordinary(owner._provider,owner._delegate,0))
        except (Unsupported, ValueError):return f
        owner._reward=reward
        return old(source)
    owner._capture=capture
    return engine

def project(f,engine):
    holder=engine._inner.delegate._reward;v=f.state.vector
    if not isinstance(holder,(Ordinary,CursedBottle)) or not holder.active or holder.provider.peek()!=holder.p:return f
    if isinstance(holder,CursedBottle) and holder.selecting and f.page==PAGES[holder.item]:
        slots=engine._source._tornado_slots
        cells=list(v);cells[2683:2748]=[2,*[203+j for j,i in slots],*[0]*(64-len(slots))]
        f=replace(f,state=replace(f.state,vector=tuple(cells)))
    view=holder.frame().policy
    if (holder.p.step_count==f.engine_steps and f.page in ('COMBAT_REWARD',*PAGES.values())
            and not view.unknown_actions and set(holder._actions)=={i for i,x in enumerate(f.supported_actions) if x}):
        return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
