"""Bind a Library's twenty real books when every held effect has the original neutral implementation."""
from numbers import Integral
import json
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.wing_removal_640.session import current_deck
from experiments.policy_neow_cards.session import require
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from ..act_two_registered_grids import session as city
from ..library_egg_belt import session as book

RULES=json.loads(Path(__file__).with_name('ORIGINAL_HOOKS.json').read_bytes())
NEUTRAL={int(w) for w,d in RULES['relics'].items() if d['hooks']==['AbstractRelic']*5}
DISCARD_ONLY={int(w) for w,d in RULES['potions'].items() if d['hooks']==['AbstractPotion']*2}
PAGE='R7_LIBRARY_NEUTRAL_PICKUP'
grid=bind(book.grid,TYPES={key:'NO_EGG' for key in book.TYPES},BOTTLES=DISCARD_ONLY)
present=bind(book.present,PAGE=PAGE)
discard=bind(book.discard,grid=grid,present=present)

def eligible(v):
    size=int(v[16])
    return (1<=size<=5 and set(v[17:17+size])<=DISCARD_ONLY|{0} and not any(v[17+size:22])
            and 0<v[22]<96 and set(dict(book.relics(v)))<=NEUTRAL)

def origin(f,raw,a):
    if f is None or f.done or a!=110 or f.page!='DELEGATED' or raw is None or raw.engine_steps!=f.engine_steps:return False
    return (f.state.vector[4:10]==(2,20,1,0,3,book.library.EVENT['THE_LIBRARY']) and f.supported_actions[110]
            and eligible(f.state.vector) and any((b.policy_id,b.simulator_id,b.operation)==(110,81,'choose_event_option') for b in raw.bindings))

def install(e):
    if getattr(e,'_r7_library_effects_installed',False):return e
    previous=e.step
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;raw=e._raw
            if f is not None and f.page==PAGE:
                p=e._library_neutral_position
                if p is None or f.frame_id!=frame_id or raw is not p.raw or raw is not e._source._current or e._source._env.steps!=raw.engine_steps:
                    raise StaleFrameError('The original Library book grid has moved')
                if action_version!=f.action_version:raise InterfaceMismatch('Different Library interface')
                if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:
                    raise UnverifiedSemanticsError('Select a real book or discard a held bottle')
                bound=grid(e,p.page,p.start)
                require(bound and bound[0]==p.shown and current_deck(e)==p.owned,'Library rows or owned cards changed')
                if 105<=a<110:return discard(e,p,a)
                result=city.library_settle(e,p,a-110)
                e._library_neutral_position=None
                return result
            start=None
            if raw is e._source._current and origin(f,raw,a):
                start=book.library.reader().random_state(e._source._env)
                owned=current_deck(e)
            result=previous(a,frame_id=frame_id,action_version=action_version)
            if start is None or result.page!='GRID_UNVERIFIED':return result
            v=f.state.vector;w=result.state.vector
            if result.engine_steps!=f.engine_steps+1 or w[:6]!=v[:6] or w[10:26]!=v[10:26] or w[32:322]!=v[32:322] or current_deck(e)!=owned:
                return result
            bound=grid(e,result,start)
            if not bound:return result
            p=e._library_neutral_position=book.Reading(f,result,e._raw,owned,start,bound[0])
            return present(e,p,bound[1])
    e.step=advance;e._r7_library_effects_installed=True
    return e
