"""Original reward ↔ map with the same pending bottles, room, shop and random streams."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.reward_ui_adapter.adapter import require
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ....death_family.thief_rewards.observation.build import build
from .. import session as belt

HERE=Path(__file__).resolve().parent
WIDTH=6


@lru_cache(maxsize=1)
def physical():
    with TemporaryDirectory() as folder:
        return build(folder,HERE/'room.cpp','_r7_return_to_cauldron')


def pending(e):
    mark=getattr(e,'_retail_cauldron_return',None)
    if mark is not None:
        env,loc,_,ids=mark
        raw=e._raw
        if raw is not None and env is e._source._env and raw.raw_base[6]==5 and raw.raw_base[3:6]+raw.raw_base[10:12]==loc:
            if tuple(physical().bottles(env))!=ids:raise InterfaceMismatch('The remembered reward container changed on the map')
            return mark
        e._retail_cauldron_return=None
    return None


def installed_reward(e):
    holder=e._inner.delegate._reward
    return holder if type(holder) is belt.MerchantBelt and holder.active and holder.p==holder.provider.peek() else None


def buttons(f,add,remove):
    mask=list(f.supported_actions)
    for aid in remove:mask[aid]=False
    for aid in add:mask[aid]=True
    mask=tuple(mask)
    return replace(f,supported_actions=mask,policy_mask=mask if f.policy_mask is not None else None)


def install(e):
    if getattr(e,'_has_reversible_cauldron',False):return e
    original_step=e.step

    def decorate(f):
        if f.done:
            e._retail_cauldron_return=None
        elif f.page=='COMBAT_REWARD' and installed_reward(e):
            f=buttons(f,(171,),(176,))
        elif pending(e):
            f=buttons(f,(176,),())
        e._current=f
        return f

    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current
            mark=pending(e)
            holder=installed_reward(e) if f and f.page=='COMBAT_REWARD' else None
            valid_id=isinstance(a,Integral) and not isinstance(a,bool)
            opening=valid_id and a==171 and holder is not None
            returning=valid_id and a==176 and mark is not None
            if not (opening or returning):
                return decorate(original_step(a,frame_id=frame_id,action_version=action_version))
            if f.frame_id!=frame_id or e._raw is not e._source._current:
                raise StaleFrameError('The map or merchant reward has changed')
            if action_version!=f.action_version or not f.supported_actions[a]:
                raise InterfaceMismatch('The map button is absent from this interface version')
            env=e._source._env;setup=e._inner.delegate
            ids=tuple(physical().bottles(env))
            old=e._raw.raw_base
            if opening:
                require(ids==tuple(int(row[1]) for row in holder._read() if row[0]==3),'Potion identities no longer match the open reward')
            else:
                _,_,holder,expected=mark
                require(ids==expected,'The remembered Cauldron changed')
            physical().flip(env,f.engine_steps,opening,ids)
            current=e._source._capture()
            require(current.raw_base[:6]==old[:6] and current.raw_base[10:26]==old[10:26]
                    and current.raw_base[32:112]==old[32:112] and current.raw_base[706:898]==old[706:898],
                    'Viewing another screen changed the player or room')
            inner=e._inner
            core=inner._core
            core._current=getattr(core,'project_captured',_model_frame)(current)
            if opening:
                setup._reward=None
                e._retail_cauldron_return=(env,old[3:6]+old[10:12],holder,ids)
            else:
                setup._reward=holder
                holder.p=holder.provider.peek();holder.rows=holder._read();holder.active=True;holder._publish()
                e._retail_cauldron_return=None
            restored=inner._sync(setup._capture(core._current))
            e._sync(e._publish_inner(restored),None)
            out=decorate(e._current)
            require(out.engine_steps==f.engine_steps+1 and out.state.vector[6]==(5 if opening else 2),
                    'The original Cauldron navigation did not settle once')
            return out
    e.step=advance;e._has_reversible_cauldron=True
    return e


def vector(e):
    mark=pending(e)
    if mark is None:return (0,)*WIDTH
    ids=mark[-1]
    return (1,)+ids+(0,)*(5-len(ids))
