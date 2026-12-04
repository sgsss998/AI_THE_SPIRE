"""Act II Augmenter. Bind each click to its physical card and commit only after two distinct clicks."""
from dataclasses import dataclass, replace
import json
from numbers import Integral
from pathlib import Path
from uuid import uuid4
from experiments.action193_grid.session import witness
from experiments.common_relic193.rules import relic_id
from experiments.permanent_grid193.session import bound, deck
from experiments.policy_neow_cards.session import require
from experiments.wing_removal_640.session import NEVER_REMOVE, current_deck
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from ...grids.session import EVENT,Picker
from ...shop_range.followup.effects import Sequence,reader

PAGE='R7_AUGMENTER_TWO_CARDS'
POOL=tuple(json.loads(Path(__file__).with_name('POOLS.json').read_bytes())['green'])
GREEN=frozenset((*POOL,'Strike_G','Defend_G','Neutralize','Survivor'))
WITNESSED={relic_id(n) for n in ('SLAVERS_COLLAR','ANCIENT_TEA_SET','WRIST_BLADE','ORICHALCUM','PANDORAS_BOX','MATRYOSHKA','ART_OF_WAR','NINJA_SCROLL','RUNIC_PYRAMID','RING_OF_THE_SNAKE')}

@dataclass
class Choice:
    offer:object
    base:object
    raw:object
    cards:tuple
    positions:tuple
    rng:tuple
    first:int|None=None

def origin(frame,raw,a):
    if not (frame and raw and a==111 and frame.page=='DELEGATED' and frame.supported_actions[111] and bound(raw)):return False
    v=frame.state.vector
    return (v[4:10]==(2,20,1,0,3,EVENT['AUGMENTER']) and not any(v[17:22])
            and {int(x) for x in v[32:112:2] if x}<=WITNESSED
            and raw.engine_steps==frame.engine_steps and any((b.policy_id,b.simulator_id,b.operation)==(111,82,'choose_event_option') for b in raw.bindings))

def inspect(engine,offer,base,cards,rng):
    raw=engine._raw;env=engine._source._env;v=base.state.vector;old=offer.state.vector
    if (base.page!='GRID_UNVERIFIED' or not bound(raw) or raw is not engine._source._current or raw.engine_steps!=base.engine_steps
        or base.engine_steps!=offer.engine_steps+1 or v[:6]!=old[:6] or v[16:26]!=old[16:26] or v[32:322]!=old[32:322]
        or v[26:29]!=(1,2,0) or v[6:8]!=(4,0) or current_deck(engine)!=cards or deck(v)!=tuple(c[:2] for c in cards)
        or len(cards)!=v[22] or any(c[3] for c in cards) or reader().streams(env)[1]!=rng):return None
    names=engine._source._backend.CARD_IDS
    positions=tuple(i for i,c in enumerate(cards) if names[c[0]-1] not in NEVER_REMOVE)
    if not 2<=len(positions)<=60 or any(names[cards[i][0]-1] not in GREEN for i in positions):return None
    live=witness().describe(env)
    if (not live['active'] or (live['steps'],live['task'],live['required'],live['selected'])!=(base.engine_steps,1,2,0)
        or v[1769]!=len(positions) or len(raw.choice_metadata['choices'])!=len(positions) or
        tuple(i for i,bit in enumerate(raw.backend_mask) if bit)!=tuple(range(81,81+len(positions))) or
        tuple(live['rows'])!=tuple((cards[i][0]-1,bool(cards[i][1]),i) for i in positions)):return None
    for j,(i,record) in enumerate(zip(positions,raw.choice_metadata['choices'])):
        cid,up=cards[i][:2];link=record['source_ref']
        if (not record['described'] or not record['legal'] or (record['slot'],record['sim_action'],record['kind_name'])!=(j,81+j,'CARD')
            or record['parameters'][:2]!=(cid,up) or record['card_identity']['native_id']!=names[cid-1]
            or (link['container'],link['public_slot'])!=('gc.info.toSelectCards.public_grid',j)
            or v[322+6*j:328+6*j]!=(1,cid,up,0,0,1)):return None
    return Choice(offer,base,raw,cards,positions,rng)

def project(engine,p):
    v=list(p.base.state.vector);v[9]=EVENT['AUGMENTER'];v[28]=int(p.first is not None)
    v[2683:2748]=[2,*[203+i for i in p.positions],*[0]*(64-len(p.positions))]
    for j,i in enumerate(p.positions):v[325+j*6]=int(i==p.first)
    legal=tuple(110<=a<110+len(p.positions) for a in range(len(p.base.supported_actions)))
    engine._current=replace(p.base,frame_id=str(uuid4()),page=PAGE,state=replace(p.base.state,vector=tuple(v)),supported_actions=legal,policy_mask=legal,action_gaps=())
    return engine._current

def expected(originals,stream):
    rng=Sequence(stream);out=[]
    for old in originals:
        targets=[c for c in POOL if c!=old]
        out.append(targets[rng.integer(len(targets))])
    return tuple(out),rng.state()

def commit(engine,p,second):
    env=engine._source._env;raw=p.raw;selected=(p.first,second);names=engine._source._backend.CARD_IDS
    new,rng_end=expected([names[p.cards[i][0]-1] for i in selected],p.rng)
    engine._current=None
    for n,i in enumerate(selected):
        w=witness().describe(env)
        require(w['active'] and (w['task'],w['required'],w['selected'],w['steps'])==(1,2,n,p.raw.engine_steps+n),'Augmenter selection changed')
        matches=[j for j,(cid,up,pos) in enumerate(w['rows']) if pos==i and (cid+1,int(up))==p.cards[i][:2]]
        require(len(matches)==1,'Augmenter lost the selected occurrence')
        aid=81+matches[0];require(env.is_valid(aid) and env.step(aid) and env.steps==raw.engine_steps+1,'Augmenter did not record one physical selection')
        raw,post=engine._refresh(raw,aid)
        if not n:require(current_deck(engine)==p.cards and reader().streams(env)[1]==p.rng,'First choice consumed cards or randomness')
    after=current_deck(engine);w=post.state.vector;v=p.base.state.vector
    survivors=tuple(c for i,c in enumerate(p.cards) if i not in selected)
    require(post.page=='DELEGATED' and w[6]==5 and w[:6]==v[:6] and w[16:24]==v[16:24] and w[32:112]==v[32:112]
        and after[:-2]==survivors and tuple(names[c[0]-1] for c in after[-2:])==new and all(c[1:]==(0,0,False) for c in after[-2:])
        and reader().streams(env)[1]==rng_end and deck(w)==tuple(c[:2] for c in after),'Augmenter physical cards, randomness or settlement differ')
    engine._augmenter=None
    engine._r7_picker=Picker(1,'AUGMENTER',p.offer,p.base,p.raw,p.cards,p.positions,(),mapped=post,final_raw=raw)
    return engine._r7_grid_result(engine._r7_picker)

def install(engine):
    prior=engine.step
    def advance(a,*,frame_id,action_version):
        with engine._lock:
            f=engine._current;raw=engine._raw;env=engine._source._env
            if f and f.page==PAGE:
                p=engine._augmenter
                if f.frame_id!=frame_id or raw is not p.raw or raw is not engine._source._current or env.steps!=raw.engine_steps:raise StaleFrameError('Expired Augmenter selection')
                if action_version!=f.action_version:raise InterfaceMismatch('Different Augmenter action version')
                if isinstance(a,bool) or not isinstance(a,Integral) or not 110<=a<110+len(p.positions):raise UnverifiedSemanticsError('Select a displayed physical card')
                require(current_deck(engine)==p.cards and reader().streams(env)[1]==p.rng,'Augmenter source deck or RNG changed')
                pos=p.positions[a-110]
                if p.first is not None and p.first!=pos:return commit(engine,p,pos)
                p.first=pos if p.first is None else None
                return project(engine,p)
            hit=raw is engine._source._current and origin(f,raw,a)
            if hit:cards=current_deck(engine);rng=reader().streams(env)[1]
            result=prior(a,frame_id=frame_id,action_version=action_version)
            if hit:
                candidate=inspect(engine,f,result,cards,rng)
                if candidate:
                    engine._augmenter=candidate
                    return project(engine,candidate)
            return result
    engine.step=advance
    return engine
