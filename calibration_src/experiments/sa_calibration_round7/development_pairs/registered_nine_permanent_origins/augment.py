"""The Drug Dealer's two-card grid includes the bottled skill and records the physical source of both transforms."""
from numbers import Integral
from ..registered_permanent_transforms import session as old,rules
from ..event_deck_selection import session as event
from ..discovery_boundaries.smith import references
ALLOWED={event.relic_id(n) for n in ('CURSED_KEY','ORICHALCUM','STRAWBERRY','BOTTLED_LIGHTNING','CALLING_BELL','REGAL_PILLOW','ETERNAL_FEATHER','GAMBLING_CHIP')}
LIGHTNING=event.relic_id('BOTTLED_LIGHTNING')
def positions(e,f,raw,deck):
    if not (f.page=='GRID_UNVERIFIED' and raw is e._source._current and raw.engine_steps==f.engine_steps and event.grid.bound(raw)):return ()
    v=raw.raw_base;held={n for n in v[32:112:2] if n}
    if v[6:9]!=(4,0,3) or v[26:29]!=(1,2,0) or any(v[17:22]) or LIGHTNING not in held or held-ALLOWED or event.grid.deck(v)!=tuple(c[:2] for c in deck):return ()
    refs=references(f,e).state.vector[3115:3118]
    if refs[0] or refs[2] or not refs[1] or {i+1 for i,c in enumerate(deck) if c[3]}!={refs[1]}:return ()
    ids=e._source._backend.CARD_IDS
    if any(c[2] or c[1] not in (0,1) for c in deck):return ()
    slots=tuple(i for i,c in enumerate(deck) if ids[c[0]-1] not in event.NEVER_REMOVE)
    if not 2<=len(slots)<=60:return ()
    meta=event.grid.witness().describe(e._source._env);wire=raw.choice_metadata['choices']
    if (not meta['active'] or (meta['task'],meta['required'],meta['selected'],meta['steps'])!=(1,2,0,raw.engine_steps)
        or not len(slots)==len(meta['rows'])==meta['count']==len(wire) or {j for j,b in enumerate(raw.backend_mask) if b}!=set(range(81,81+len(slots)))):return ()
    for j,(pos,physical,desc) in enumerate(zip(slots,meta['rows'],wire,strict=True)):
        cid,up=deck[pos][:2];ref=desc['source_ref']
        if (tuple(physical)!=(cid-1,bool(up),pos) or not desc['legal'] or not desc['described'] or (desc['kind_name'],desc['slot'],desc['sim_action'])!=('CARD',j,81+j)
                or tuple(desc['parameters'][:2])!=(cid,up) or desc['card_identity']['native_id']!=ids[cid-1] or (ref['container'],ref['public_slot'])!=('gc.info.toSelectCards.public_grid',j)
                or v[322+6*j:328+6*j]!=(1,cid,up,0,0,1)):return ()
    return slots

def install(e):
    if getattr(e,'_bottled_drug_dealer',False):return e
    previous=e.step;active=None
    def advance(a,*,frame_id,action_version):
        nonlocal active
        with e._lock:
            f=e._current;env=e._source._env
            if active is not None and f is active.public:
                p=active;raw=p.final_raw if p.mapped else p.raw
                if f.frame_id!=frame_id or raw is not e._source._current or raw is not e._raw or raw.engine_steps!=env.steps:raise event.StaleFrameError('Expired Drug Dealer card')
                if f.action_version!=action_version:raise event.InterfaceMismatch('Different Drug Dealer action version')
                if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:raise event.UnverifiedSemanticsError('Unavailable Drug Dealer input')
                if p.phase=='LEAVE':active=None;e._current=p.mapped;return p.mapped
                event.grid.require(event.current_deck(e)==p.cards and positions(e,p.base,p.raw,p.cards)==p.positions and event.effects.reader().streams(env)[1]==p.rng,'Drug Dealer occurrence or random state changed')
                slot=event.choice_slot(a)
                if p.selected is None or p.selected==slot:
                    p.selected=slot if p.selected is None else None;return old.show(e,p,'GRID')
                chosen=(p.positions[p.selected],p.positions[slot])
                event.grid.require(rules.settle(e,p,chosen,True),'Unexpected Drug Dealer draw or surviving bottle')
                return old.show(e,p,'LEAVE')
            active=None;match=old.origin(e,f,a)
            if match==('AUGMENTER',2):
                deck=event.current_deck(e);rng=event.effects.reader().streams(env)[1]
            out=previous(a,frame_id=frame_id,action_version=action_version)
            if match!=('AUGMENTER',2) or out.page!='GRID_UNVERIFIED' or event.current_deck(e)!=deck or not event.payment(e,f,out,'AUGMENTER',None):return out
            slots=positions(e,out,e._raw,deck)
            if not slots:return out
            p=event.grid.Picker(1,'AUGMENTER',f,out,e._raw,deck,slots,());p.rng,p.required=rng,2
            e._r7_picker=None;active=p;return old.show(e,p,'GRID')
    e.step=advance;e._bottled_drug_dealer=True;return e
def project(f,e):return f
