"""Describe single and double original transform menus using retained physical master-deck positions."""
from dataclasses import replace
from numbers import Integral
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..event_deck_selection import session as event
from ...deep_events.augmenter import session as double
from . import rules

PAIRS={(event.grid.EVENT['AUGMENTER'],1):('AUGMENTER',2),
       (event.grid.EVENT['TRANSMORGRIFIER'],0):('TRANSMORGRIFIER',1)}
origin=bind(event.origin,EVENTS=PAIRS)

def positions(engine,raw,cards,count):
    if count==1:return event.positions(engine,raw,cards,1)
    if raw is not engine._source._current or not event.grid.bound(raw):return ()
    v=raw.raw_base;rows=event.grid.witness().describe(engine._source._env)
    if (v[6:9]!=(4,0,3) or v[26:29]!=(1,2,0) or event.grid.deck(v)!=tuple(c[:2] for c in cards)
            or not rows['active'] or (rows['task'],rows['required'],rows['selected'],rows['steps'])!=(1,2,0,raw.engine_steps)):
        return ()
    names=engine._source._backend.CARD_IDS
    slots=tuple(i for i,c in enumerate(cards) if not c[3] and names[c[0]-1] not in event.NEVER_REMOVE)
    refs=event.references(engine._current,engine).state.vector[3115:3118]
    if ({i for i,c in enumerate(cards) if c[3]}!={int(r)-1 for r in refs if r}
            or any((rid in v[32:112:2])!=bool(r) for rid,r in zip(event.BOTTLES,refs))):return ()
    choices=raw.choice_metadata['choices']
    if (not 2<=len(slots)<=60 or len(slots)!=len(choices) or rows['count']!=len(slots)
            or [j for j in range(81,145) if raw.backend_mask[j]]!=list(range(81,81+len(slots)))):return ()
    if tuple(rows['rows'])!=tuple((cards[i][0]-1,bool(cards[i][1]),i) for i in slots):return ()
    for j,(i,c) in enumerate(zip(slots,choices)):
        cid,up=cards[i][:2];link=c['source_ref']
        if (not c['described'] or not c['legal'] or (c['slot'],c['sim_action'],c['kind_name'])!=(j,81+j,'CARD')
                or c['parameters'][:2]!=(cid,up) or c['card_identity']['native_id']!=names[cid-1]
                or (link['container'],link['public_slot'])!=('gc.info.toSelectCards.public_grid',j)
                or v[322+6*j:328+6*j]!=(1,cid,up,0,0,1)):return ()
    return slots

def show(engine,p,phase):
    if phase=='GRID':p.selectable=rules.options(engine,p)
    out=event.page(engine,p,phase)
    if phase=='GRID' and p.required==2:
        v=list(out.state.vector);v[28]=int(p.selected is not None)
        out=replace(out,page=double.PAGE,state=replace(out.state,vector=tuple(v)))
    p.public=engine._current=out
    return out

def potion(e,p,raw,a):
    env=e._source._env;old=raw.raw_base;using=a in p.drinks;slot=a-(70 if using else 105)
    eid=p.drinks[a] if using else 75+slot
    rng=event.effects.reader().streams(env)[0] if using and old[17+slot]==event.effects.BREW else None
    event.grid.require(env.is_valid(eid) and env.step(eid) and env.steps==raw.engine_steps+1,'Transform potion changed the physical step')
    now,base=e._refresh(raw,eid);w=now.raw_base
    if using:event.grid.require(event.unchanged_rewards(old,w,slot) and event.OrdinaryBelt._drink(old,w,slot,rng,env),'Unverified event potion use')
    else:event.grid.require(w[:17]==old[:17] and w[17:22]==old[17:17+slot]+(0,)+old[18+slot:22] and w[22:322]==old[22:322],'Unverified event potion discard')
    if p.mapped:p.final_raw,p.mapped=now,base
    else:
        p.base,p.raw=base,now
        event.grid.require(positions(e,now,p.cards,p.required)==p.positions and event.effects.reader().streams(env)[1]==p.rng,'Potion disturbed the transform')
    return show(e,p,p.phase)

def install(e):
    if getattr(e,'_verified_event_transform',False):return e
    previous=e.step;active=None
    def advance(a,*,frame_id,action_version):
        nonlocal active
        with e._lock:
            f=e._current;env=e._source._env
            if active is not None and f is active.public:
                p=active;raw=p.final_raw if p.mapped else p.raw
                if f.frame_id!=frame_id or e._raw is not raw or raw is not e._source._current or env.steps!=raw.engine_steps:
                    raise event.StaleFrameError('Physical transform selection expired')
                if action_version!=f.action_version:raise event.InterfaceMismatch('Different transform interface')
                if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:
                    raise event.UnverifiedSemanticsError('Unavailable transform input')
                if a in p.drinks or 105<=a<110:return potion(e,p,raw,a)
                if p.phase=='LEAVE':
                    active=None;e._current=p.mapped;return p.mapped
                event.grid.require(event.current_deck(e)==p.cards and positions(e,raw,p.cards,p.required)==p.positions
                                   and event.effects.reader().streams(env)[1]==p.rng,'Original card or RNG moved')
                if p.phase=='PREVIEW':
                    if a==173:p.selected=None;return show(e,p,'GRID')
                    chosen=(p.positions[p.selected],)
                else:
                    j=event.choice_slot(a)
                    if p.required==1:p.selected=j;return show(e,p,'PREVIEW')
                    if p.selected is None or p.selected==j:
                        p.selected=j if p.selected is None else None
                        return show(e,p,'GRID')
                    chosen=(p.positions[p.selected],p.positions[j])
                event.grid.require(rules.settle(e,p,chosen,True),'Actual ordered transform differs from the verified pool, inventory or source')
                return show(e,p,'LEAVE')
            active=None
            found=origin(e,f,a)
            if found:
                cards=event.current_deck(e);rng=event.effects.reader().streams(env)[1]
            result=previous(a,frame_id=frame_id,action_version=action_version)
            if not found or not result.action_gaps:return result
            label,count=found;base=result
            if base.page==event.grid.PREFIX+'GRID' and e._r7_picker:base=e._r7_picker.base
            if base.page!='GRID_UNVERIFIED' or event.current_deck(e)!=cards or not event.payment(e,f,base,label,None):return result
            slots=positions(e,e._raw,cards,count)
            if not slots:return result
            p=event.grid.Picker(1,label,f,base,e._raw,cards,slots,())
            p.rng,p.required=rng,count
            active=p;e._r7_picker=None
            return show(e,p,'GRID')
    e.step=advance;e._verified_event_transform=True
    return e

def project(frame,engine):return frame
