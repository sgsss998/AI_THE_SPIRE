"""Bind both choices from Empty Cage to original permanent deck slots, including equal cards."""
from numbers import Integral
from ...boss_victory import astrolabe as old
from ...event_results.session import relics
from ...grids.session import DOLL,BOTTLES
from experiments.common_relic193.rules import relic_id
from experiments.policy_neow_cards.session import require

CAGE=relic_id('EMPTY_CAGE')
PAGE='BOSS_EMPTY_CAGE_GRID'

def entered(e,prior,f,a):
    if prior is None or prior.page!=old.PICKER or not 110<=a<=112 or f.page!='GRID_UNVERIFIED':return None
    v,w=prior.state.vector,f.state.vector;at=322+6*(a-110);raw=e._raw
    if (v[at:at+6]!=(2,CAGE,0,0,0,1) or w[6:10]!=(4,0,8,0) or w[26:29]!=(4,2,0)
            or w[:6]!=v[:6] or w[12:23]!=v[12:23] or relics(w)!=relics(v)+((CAGE,0),)
            or w[706:898]!=v[706:898] or not old.bound(raw) or raw is not e._source._current
            or set(w[32:112:2])&({DOLL}|set(BOTTLES))):return None
    cards=old.current_deck(e);names=e._source._backend.CARD_IDS
    slots=tuple(j for j,c in enumerate(cards) if names[c[0]-1] not in old.NEVER_REMOVE)
    live=old.witness().describe(e._source._env);wire=raw.choice_metadata['choices']
    if (not 2<len(slots)<=64 or not live['active'] or (live['steps'],live['task'],live['required'],live['selected'])!=(f.engine_steps,4,2,0)
            or list(live['rows'])!=[(cards[j][0]-1,bool(cards[j][1]),j) for j in slots] or len(wire)!=len(slots)
            or not all(raw.backend_mask[81+i] and w[322+6*i:328+6*i]==(1,*cards[j][:2],0,0,1)
                       and (item['slot'],item['sim_action'],item['legal'],item['kind_name'])==(i,81+i,True,'CARD')
                       and item['source_ref']['container']=='gc.info.toSelectCards.public_grid' and item['source_ref']['public_slot']==i
                       for i,(item,j) in enumerate(zip(wire,slots,strict=True)))):return None
    return old.Grid(f,raw,cards,slots)

def install(engine):
    previous=engine.step
    def show(g):
        v=list(g.frame.state.vector);v[28]=len(g.selected)
        v[2683:2748]=[2,*[203+j for j in g.positions],*[0]*(64-len(g.positions))]
        for i,pos in enumerate(g.positions):v[325+6*i]=int(pos in g.selected)
        return engine._remove_publish(g.frame,v,PAGE,[old.choice_action(i) for i in range(len(g.positions))],complete=not any(v[17:22]))
    def settle(g):
        env=engine._source._env;raw=g.raw;engine._current=None
        for n,pos in enumerate(g.selected):
            live=old.witness().describe(env)
            require(live['active'] and (live['task'],live['required'],live['selected'],live['steps'])==(4,2,n,g.raw.engine_steps+n),
                    'The selected pair no longer belongs to this chest')
            slots=[k for k,(cid,up,loc) in enumerate(live['rows']) if loc==pos and (cid+1,int(up))==g.deck[pos][:2]]
            require(len(slots)==1 and env.is_valid(81+slots[0]) and env.step(81+slots[0]),'A selected permanent instance is no longer present')
            raw,frame=engine._refresh(raw,81+slots[0])
            if n==0:require(old.current_deck(engine)==g.deck,'First click changed master deck')
        v,w=g.frame.state.vector,frame.state.vector
        removed=sum(engine._source._backend.CARD_IDS[g.deck[j][0]-1]=='Parasite' for j in g.selected)
        maximum=max(1,v[1]-3*removed)
        require(w[6:10]==(3,0,8,0) and w[:6]==(min(v[0],maximum),maximum,*v[2:6]) and w[12:22]==v[12:22]
                and w[23:26]==v[23:26] and w[32:322]==v[32:322] and frame.supported_actions[171]
                and old.current_deck(engine)==tuple(c for j,c in enumerate(g.deck) if j not in g.selected),
                'Empty Cage changed an unselected card, relic, key or wallet')
        return frame
    def step(action_id,*,frame_id,action_version):
        with engine._lock:
            f=engine._current
            if f is None or f.page!=PAGE:
                result=previous(action_id,frame_id=frame_id,action_version=action_version)
                grid=entered(engine,f,result,action_id)
                if grid is None:return result
                engine._empty_cage_grid=grid
                return show(grid)
            g=engine._empty_cage_grid
            if f.frame_id!=frame_id or engine._raw is not g.raw or engine._source._current is not g.raw or engine._source._env.steps!=g.raw.engine_steps:
                raise old.StaleFrameError('This Empty Cage selection expired')
            if action_version!=old.POLICY_VERSION:raise old.InterfaceMismatch('Expected A193')
            if not isinstance(action_id,Integral) or isinstance(action_id,bool) or not 0<=action_id<old.ACTION_COUNT or not f.supported_actions[action_id]:
                raise old.UnverifiedSemanticsError('Select an available permanent card')
            require(old.current_deck(engine)==g.deck,'Deck no longer matches the open chest')
            pos=g.positions[old.choice_slot(action_id)]
            g.selected=tuple(j for j in g.selected if j!=pos) if pos in g.selected else (*g.selected,pos)
            return settle(g) if len(g.selected)==2 else show(g)
    engine.step=step
    return engine
