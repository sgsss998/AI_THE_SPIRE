"""Register Duplicator's one-click, exact-instance copy with six acquisition-neutral relics."""
from dataclasses import replace
from numbers import Integral
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_duplicator import session as old
from ..event_deck_selection import session as cards
EXTRA={cards.relic_id(n) for n in ('ASTROLABE','STRAWBERRY','LETTER_OPENER','FUSION_HAMMER','BRONZE_SCALES','SINGING_BOWL','BLACK_STAR','MANGO','DU_VU_DOLL')}
DOLL=cards.relic_id('DU_VU_DOLL')
skip=bind(cards.origin,EVENTS={(old.grid.EVENT['DUPLICATOR'],1):('DUPLICATOR',0)})

def correct_copy(env,v,deck,index,streams):
    if DOLL not in v[32:112:2] or cards.CARD_TYPES.get(str(deck[index][0]-1))!='CURSE':
        return old.exact_copy(env,v,deck,index,streams)
    held=list(v[32:112]);offset=2*held[::2].index(DOLL)+1;held[offset]+=1
    adjusted=v[:32]+tuple(held)+v[112:]
    return old.exact_copy(env,adjusted,deck,index,streams)

positions=bind(old.positions,NEUTRAL=old.NEUTRAL|EXTRA,exact_copy=correct_copy)

def leave(e,offer,base,raw,deck,mapped,final):
    e._r7_picker=old.grid.Picker(5,'DUPLICATOR',offer,base,raw,deck,tuple(range(len(deck))),(),mapped=mapped,final_raw=final)
    result=e._r7_grid_result(e._r7_picker)
    v=result.state.vector
    e._current=replace(result,state=replace(result.state,vector=v[:32]+mapped.state.vector[32:112]+v[112:]))
    return e._current

def install(e):
    if getattr(e,'_neutral_duplicator',False):return e
    previous=e.step;active=None
    def advance(a,*,frame_id,action_version):
        nonlocal active
        with e._lock:
            f=e._current;env=e._source._env
            if active is not None and f is active[0]:
                _,offer,base,raw,deck,streams=active
                if f.frame_id!=frame_id or e._raw is not raw or raw is not e._source._current or env.steps!=raw.engine_steps:raise cards.StaleFrameError('Expired Duplicator occurrence')
                if action_version!=f.action_version:raise cards.InterfaceMismatch('Different Duplicator action version')
                if isinstance(a,bool) or not isinstance(a,Integral) or not 110<=a<110+len(deck):raise cards.UnverifiedSemanticsError('Unavailable Duplicator card')
                index=a-110
                old.grid.require(old.physical_deck(env)==deck and cards.effects.reader().streams(env)==streams,'Original card or RNG changed')
                old.grid.require(env.is_valid(81+index) and env.step(81+index) and env.steps==raw.engine_steps+1 and correct_copy(env,raw.raw_base,deck,index,streams),'Incorrect card copy or acquisition effect')
                newer,mapped=e._refresh(raw,81+index)
                old.grid.require(mapped.page=='DELEGATED' and mapped.state.vector[6]==5,'Unknown Duplicator exit')
                active=None;return leave(e,offer,base,raw,deck,mapped,newer)
            active=None;matched=old.origin(e,f,a);decline=skip(e,f,a)
            if decline:
                prior=e._raw;original=old.physical_deck(env);streams=cards.effects.reader().streams(env)
            out=previous(a,frame_id=frame_id,action_version=action_version)
            if decline and out.page=='DELEGATED' and out.state.vector[6]==5 and not any(f.state.vector[17:22]):
                v,w=f.state.vector,out.state.vector;held={k for k in v[32:112:2] if k}
                if (held.intersection(EXTRA) and not held-(old.NEUTRAL|EXTRA) and w[:6]==v[:6] and w[12:26]==v[12:26]
                        and w[32:112]==v[32:112] and old.physical_deck(env)==original and cards.effects.reader().streams(env)==streams):
                    return leave(e,f,out,prior,original,out,e._raw)
            if not matched or out.page!='GRID_UNVERIFIED' or not EXTRA.intersection(f.state.vector[32:112:2]):return out
            verified=positions(e,out)
            if not verified:return out
            deck,streams=verified;v=list(cards.references(out,e).state.vector);v[9]=old.grid.EVENT['DUPLICATOR']
            v[2683:2748]=[2,*range(203,203+len(deck)),*([0]*(64-len(deck)))]
            legal=tuple(110<=i<110+len(deck) for i in range(len(out.supported_actions)))
            view=replace(out,page=old.PAGE,frame_id=str(old.grid.uuid4()),state=replace(out.state,vector=tuple(v)),supported_actions=legal,policy_mask=legal,action_gaps=())
            active=(view,f,out,e._raw,deck,streams);e._current=view;return view
    e.step=advance;e._neutral_duplicator=True;return e

def project(f,e):return f
