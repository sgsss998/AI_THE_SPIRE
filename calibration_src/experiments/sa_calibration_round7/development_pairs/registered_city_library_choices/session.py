"""Expose the Library when Darkstone Periapt's curse trigger is inapplicable to all twenty generated books."""
from numbers import Integral
from experiments.reward_ui_adapter.adapter import require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ..registered_library_effects import session as prior
from ...linked_loot import bottle

PAGE='R7_LIBRARY_PERIAPT_BOOKS'
DARK=prior.book.relic_id('DARKSTONE_PERIAPT')
ALLOWED=prior.NEUTRAL|{DARK}

def eligible(v):
    size=int(v[16]);owned=set(dict(prior.book.relics(v)))
    return (DARK in owned and owned<=ALLOWED and 1<=size<=5
            and set(v[17:17+size])<=prior.DISCARD_ONLY|{0} and not any(v[17+size:22]) and 0<v[22]<96)

origin=bind(prior.origin,eligible=eligible)
present=bind(prior.book.present,PAGE=PAGE)

def grid(engine,frame,start):
    binding=prior.grid(engine,frame,start)
    if binding is None:return None
    cards,_=binding
    if any(prior.book.TYPES[str(w-1)] not in ('ATTACK','SKILL','POWER') for w,_ in cards):return None
    return binding

discard=bind(prior.book.discard,grid=grid,present=present)

def bottles(engine):
    return tuple((n,tuple(card)) for n,card in enumerate(bottle.observer().deck(engine._source._env)) if card[3])

def install(engine):
    if getattr(engine,'_r7_periapt_library',False):return engine
    engine._r7_periapt_library=True
    previous=engine.step
    def step(action,*,frame_id,action_version):
        with engine._lock:
            frame,raw=engine._current,engine._raw
            if frame is not None and frame.page==PAGE:
                position,refs=engine._r7_periapt_books
                if (frame_id!=frame.frame_id or raw is not position.raw or raw is not engine._source._current
                        or raw.engine_steps!=engine._source._env.steps):
                    raise StaleFrameError('The twenty physical books have changed')
                if frame.action_version!=action_version:raise InterfaceMismatch('Different Library interface')
                if (isinstance(action,bool) or not isinstance(action,Integral) or not 0<=action<len(frame.supported_actions)
                        or not frame.supported_actions[action]):
                    raise UnverifiedSemanticsError('Choose one of the twenty books or discard a held potion')
                bound=grid(engine,position.page,position.start)
                require(bound and bound[0]==position.shown and prior.current_deck(engine)==position.owned and bottles(engine)==refs,
                        'Library options or an existing bottle changed')
                if 105<=action<110:return discard(engine,position,action)
                final=prior.city.library_settle(engine,position,action-110)
                require(bottles(engine)==refs,'Obtaining a Library card changed an earlier bottle')
                engine._r7_periapt_books=None
                return final
            source=None
            if raw is engine._source._current and origin(frame,raw,action):
                source=(prior.book.library.reader().random_state(engine._source._env),prior.current_deck(engine),bottles(engine))
            result=previous(action,frame_id=frame_id,action_version=action_version)
            if source is None or result.page!='GRID_UNVERIFIED':return result
            start,owned,refs=source
            v,w=frame.state.vector,result.state.vector
            if (result.engine_steps!=frame.engine_steps+1 or w[:6]!=v[:6] or w[10:26]!=v[10:26] or w[32:322]!=v[32:322]
                    or prior.current_deck(engine)!=owned or bottles(engine)!=refs):return result
            bound=grid(engine,result,start)
            if bound is None:return result
            position=prior.book.Reading(frame,result,engine._raw,owned,start,bound[0])
            engine._r7_periapt_books=(position,refs)
            return present(engine,position,bound[1])
    engine.step=step
    return engine
