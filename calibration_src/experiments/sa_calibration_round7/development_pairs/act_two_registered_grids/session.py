"""Match original Act II grid positions for neutral acquire hooks and colorless Apparitions."""
import json
from pathlib import Path
from numbers import Integral
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as local
from experiments.policy_neow_cards.session import require
from experiments.wing_removal_640.session import current_deck
from ...grids import colorless
from ...deep_events.augmenter import session as aug
from ..library_egg_belt import session as book

AUG_RELICS={aug.relic_id(n) for n in ('COFFEE_DRIPPER','POCKETWATCH','QUESTION_CARD','FUSION_HAMMER')}
LIB_RELICS={aug.relic_id(n) for n in ('COFFEE_DRIPPER','RING_OF_THE_SNAKE','INK_BOTTLE','GOLDEN_IDOL','SHURIKEN')}
ATTACK_BOTTLE={k for k,n in book.POT.items() if n=='ATTACK_POTION'}
PAGE='R7_LIBRARY_BOOKS_ATTACK_POTION'
COLORLESS_ORDER=tuple(json.loads(Path(aug.__file__).with_name('POOLS.json').read_bytes())['colorless'])
COLORLESS_SPECIAL={'Ghostly'}  # Apparition is special rarity and transforms using the colorless pool.

def draws(originals,stream):
    rng=aug.Sequence(stream);result=[]
    for card in originals:
        order=COLORLESS_ORDER if card in COLORLESS_SPECIAL or card in colorless.COLORLESS else aug.POOL
        options=[wanted for wanted in order if wanted!=card]
        result.append(options[rng.integer(len(options))])
    return tuple(result),rng.state()

aug_origin=local(aug.origin,WITNESSED=AUG_RELICS)
aug_inspect=local(aug.inspect,GREEN=aug.GREEN|colorless.COLORLESS|COLORLESS_SPECIAL)
aug_commit=local(aug.commit,expected=draws)
AUG_PAGE=aug.PAGE+'_APPARITION'
aug_project=local(aug.project,PAGE=AUG_PAGE)
install_augment=local(aug.install,PAGE=AUG_PAGE,project=aug_project,origin=aug_origin,inspect=aug_inspect,commit=aug_commit)

def library_origin(f,raw,a):
    if not f or f.done or f.page!='DELEGATED' or a!=110 or not raw or raw.engine_steps!=f.engine_steps:return False
    v=f.state.vector
    return (v[4:10]==(2,20,1,0,3,book.library.EVENT['THE_LIBRARY']) and set(dict(book.relics(v)))<=LIB_RELICS
            and int(v[16])==2 and set(v[17:19])<=ATTACK_BOTTLE|{0} and not any(v[19:22]) and 0<v[22]<96
            and f.supported_actions[110] and any((b.policy_id,b.simulator_id,b.operation)==(110,81,'choose_event_option') for b in raw.bindings))

# The original shared row validator checks the expected upgrade on every face.
# These inventories have no egg; no card type receives an on-obtain upgrade.
grid=local(book.grid,TYPES={key:'NO_EGG' for key in book.TYPES},BOTTLES=ATTACK_BOTTLE)
present=local(book.present,PAGE=PAGE)
discard=local(book.discard,grid=grid,present=present)
def library_settle(e,p,j):
    raw=p.raw;env=e._source._env;v=p.page.state.vector;eid=81+j
    require(env.is_valid(eid) and env.step(eid) and env.steps==raw.engine_steps+1,'Library did not select this book')
    final,mapped=e._refresh(raw,eid);w=mapped.state.vector
    expected=p.owned+((*p.shown[j],0,False),)
    require(mapped.page=='DELEGATED' and w[6]==5 and w[:6]==v[:6] and w[10:22]==v[10:22] and w[22]==len(expected)
            and w[23:26]==v[23:26] and w[32:322]==v[32:322] and current_deck(e)==expected and book.deck(w)==tuple(c[:2] for c in expected)
            and book.library.reader().random_state(env)==book.library.expected(p.start)[1],'Library altered its copy, resources or random stream')
    e._plain_library_position=None
    pick=e._r7_picker=book.library.Picker(6,'THE_LIBRARY',p.offer,p.page,raw,p.owned,(),(),mapped=mapped,final_raw=final)
    return e._r7_grid_result(pick)

# The parent egg/fish module already sets its own installer flag. Install this
# independent mode with its own sentinel while sharing the same bound-grid logic.
def install_library(e):
    if getattr(e,'_r7_plain_library',False):return e
    previous=e.step
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;raw=e._raw
            if f is not None and f.page==PAGE:
                p=e._plain_library_position
                if not p or f.frame_id!=frame_id or raw is not p.raw or raw is not e._source._current or e._source._env.steps!=raw.engine_steps:raise StaleFrameError('Expired Library grid')
                if action_version!=f.action_version:raise InterfaceMismatch('Different Library version')
                if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:raise UnverifiedSemanticsError('Choose a displayed book or discard the held bottle')
                binding=grid(e,p.page,p.start)
                require(binding and binding[0]==p.shown and current_deck(e)==p.owned,'Library physical position changed')
                return discard(e,p,a) if 105<=a<110 else library_settle(e,p,a-110)
            hit=raw is e._source._current and library_origin(f,raw,a)
            if hit:start=book.library.reader().random_state(e._source._env);owned=current_deck(e)
            result=previous(a,frame_id=frame_id,action_version=action_version)
            if not hit:return result
            old=f.state.vector;v=result.state.vector
            if result.engine_steps!=f.engine_steps+1 or v[:6]!=old[:6] or v[10:26]!=old[10:26] or v[32:322]!=old[32:322] or current_deck(e)!=owned:return result
            found=grid(e,result,start)
            if not found:return result
            p=e._plain_library_position=book.Reading(f,result,e._raw,owned,start,found[0])
            return present(e,p,found[1])
    e.step=advance;e._r7_plain_library=True
    return e

def install(e):
    if getattr(e,'_r7_registered_act_two',False):return e
    install_library(install_augment(e));e._r7_registered_act_two=True
    return e
