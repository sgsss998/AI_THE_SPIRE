"""Bind the Duplicator's one-click choice to each original position in the permanent deck."""
from dataclasses import replace
from numbers import Integral
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.wing_removal_640.session import observer
from ..event_deck_selection import session as cards

grid=cards.grid
origin=bind(cards.origin,EVENTS={(grid.EVENT['DUPLICATOR'],0):('DUPLICATOR',5)})
NEUTRAL={cards.relic_id(n) for n in ('RING_OF_THE_SNAKE','SMILING_MASK','BAG_OF_PREPARATION',
          'SACRED_BARK','TOY_ORNITHOPTER','PANDORAS_BOX','THE_COURIER','BOTTLED_FLAME',
          'BOTTLED_LIGHTNING','SNECKO_EYE')}
PAGE='R7_DUPLICATOR_CARD'

def physical_deck(env):
    return tuple(tuple(c) for c in observer().deck(env))

def exact_copy(env,prior,deck,index,streams):
    result=tuple(env.observe())
    card=deck[index]
    return (result[:6]==prior[:6] and result[6]==5 and result[10:22]==prior[10:22]
            and result[22]==len(deck)+1 and result[23:26]==prior[23:26]
            and result[32:112]==prior[32:112] and physical_deck(env)==deck+((*card[:3],False),)
            and cards.effects.reader().streams(env)==streams)

def positions(e,base):
    raw=e._raw;v=raw.raw_base;env=e._source._env
    deck=physical_deck(env);count=len(deck)
    if (base.page!='GRID_UNVERIFIED' or e._source._current is not raw or raw.engine_steps!=base.engine_steps
            or not grid.bound(raw) or v[6:9]!=(4,0,3) or v[26:29]!=(5,1,0)
            or len(deck)!=v[22] or count not in range(1,61)
            or tuple(c[:2] for c in deck)!=grid.deck(v) or any(c[2] for c in deck)
            or any(v[17:22]) or set(k for k,n in cards.relics(v))-NEUTRAL):
        return None
    refs=cards.references(base,e).state.vector[3114:3118]
    if {i+1 for i,c in enumerate(deck) if c[3]}!={int(x) for x in refs[1:] if x}:
        return None
    wit=grid.witness().describe(env);wire=raw.choice_metadata['choices'];names=e._source._backend.CARD_IDS
    if (not wit['active'] or (wit['task'],wit['required'],wit['selected'],wit['steps'])!=(5,1,0,raw.engine_steps)
            or tuple(wit['rows'])!=tuple((c[0]-1,bool(c[1]),i) for i,c in enumerate(deck)) or len(wire)!=count
            or {i for i,b in enumerate(raw.backend_mask) if b}!=set(range(81,81+count))):
        return None
    streams=cards.effects.reader().streams(env)
    for i,c in enumerate(wire):
        cid,up=deck[i][:2]
        if (not c['described'] or not c['legal'] or c['kind_name']!='CARD'
                or (c['slot'],c['sim_action'])!=(i,81+i) or c['parameters'][:2]!=(cid,up)
                or c['card_identity']['native_id']!=names[cid-1]
                or (c['source_ref']['container'],c['source_ref']['public_slot'])!=('gc.info.toSelectCards.public_grid',i)
                or v[322+6*i:328+6*i]!=(1,cid,up,0,0,1)):return None
        fork=env.clone()
        if not fork.is_valid(81+i) or not fork.step(81+i) or not exact_copy(fork,v,deck,i,streams):return None
    return deck,streams

def install(e):
    if getattr(e,'_verified_duplicator_cards',False):return e
    previous=e.step
    active=None
    def advance(a,*,frame_id,action_version):
        nonlocal active
        with e._lock:
            f=e._current;env=e._source._env
            if active is not None and f is active[0]:
                view,offer,base,raw,deck,streams=active
                if f.frame_id!=frame_id or e._raw is not raw or e._source._current is not raw or env.steps!=raw.engine_steps:
                    raise cards.StaleFrameError('Expired Duplicator card list')
                if action_version!=f.action_version:raise cards.InterfaceMismatch('Different Duplicator action coordinates')
                if isinstance(a,bool) or not isinstance(a,Integral) or not 110<=a<110+len(deck):
                    raise cards.UnverifiedSemanticsError('Select a physical Duplicator card')
                i=a-110
                grid.require(physical_deck(env)==deck and cards.effects.reader().streams(env)==streams,'Duplicator source changed')
                active=None
                grid.require(env.is_valid(81+i) and env.step(81+i) and env.steps==raw.engine_steps+1
                             and exact_copy(env,raw.raw_base,deck,i,streams),'Different Duplicator settlement')
                next_raw,mapped=e._refresh(raw,81+i)
                grid.require(mapped.page=='DELEGATED' and mapped.state.vector[6]==5,'Duplicator did not return to the map')
                e._r7_picker=grid.Picker(5,'DUPLICATOR',offer,base,raw,deck,tuple(range(len(deck))),(),
                                        mapped=mapped,final_raw=next_raw)
                return e._r7_grid_result(e._r7_picker)
            found=origin(e,f,a)
            out=previous(a,frame_id=frame_id,action_version=action_version)
            if not found or out.page!='GRID_UNVERIFIED':return out
            confirmed=positions(e,out)
            if confirmed is None:return out
            deck,streams=confirmed
            v=list(cards.references(out,e).state.vector)
            v[9]=grid.EVENT['DUPLICATOR']
            v[2683:2748]=[2,*range(203,203+len(deck)),*([0]*(64-len(deck)))]
            legal=tuple(110<=i<110+len(deck) for i in range(len(out.supported_actions)))
            view=replace(out,page=PAGE,frame_id=str(grid.uuid4()),state=replace(out.state,vector=tuple(v)),
                         supported_actions=legal,policy_mask=legal,action_gaps=())
            active=(view,f,out,e._raw,deck,streams);e._current=view
            return view
    e.step=advance
    e._verified_duplicator_cards=True
    return e

def project(f,e):return f
