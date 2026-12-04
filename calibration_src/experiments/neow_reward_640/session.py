"""Opt-in actual opening transaction and public curse-paid rare-card offer."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from experiments.policy_event_integration.session import load_extension
from experiments.policy_neow_cards.session import OFFER,page,require
from experiments.reward_resolution193.session import START,RING,checked_rows
from silent_env.action193 import POLICY_VERSION
from silent_env.silent_a20 import PolicyEngine,make_session as ordinary_session

HERE=Path(__file__).resolve().parent
BUILD=HERE/'build/b6d48204-5a55-4d74-8a6d-a425818c1895/BUILD.json'
PIN='3af35222cf3d310afdc7a43be692206846f30682aef9bbaa17d07ba16f00b662'
CURSES=frozenset({'Regret','Injury','Shame','Parasite','Normality','Doubt','Writhe','Pain','Decay','Clumsy'})

@lru_cache(maxsize=1)
def kernel():return load_extension(BUILD,PIN)

class Rules:
    def __init__(self,old):self.old=old
    def opening(self,env):return self.old.opening(env)
    def step(self,env,action):
        return kernel().step(env,action) if kernel().matches(env,action) else self.old.step(env,action)

def curse_offer(f,a):
    v=f.state.vector
    if (f.page!='NEOW_OFFERS' or a!=112 or f.engine_steps!=0 or v[:10]!=(59,66,99,0,1,20,1,0,10,6)
            or v[16:24]!=(2,0,0,0,0,0,13,1) or v[32:112]!=(RING,0)+(0,)*78 or v[1769]!=4
            or v[706:732:2]!=START or any(v[707:732:2]) or any(v[732:898])):return None
    if v[334:340] not in ((9,12,5,0,0,1),(9,15,5,0,0,1)):return None
    return 'COLORLESS' if v[335]==12 else 'GREEN'

def bind_rules(backing):
    source=backing._source
    require(source is backing._inner._core._session and source._current is None,'Expected one unused Neow data source')
    if not isinstance(source.neow_module,Rules):source.neow_module=Rules(source.neow_module)
    return backing

class CursedRareMixin:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            before=self._current
            origin=curse_offer(before,action_id) if before is not None else None
            result=super().step(action_id,frame_id=frame_id,action_version=action_version)
            if not origin or result.page!='REWARD_UNVERIFIED':return result
            require(isinstance(self._source.neow_module,Rules),'Missing original curse-order kernel')
            raw=self._raw;leg=self._legacy;inner=self._inner;src=leg._source
            require(raw is self._source._current and leg._current is self._bound and src is inner._current and not raw.done
                    and raw.engine_steps==src.engine_steps==result.engine_steps==self._source._env.steps==1
                    and raw.packet_sha256==raw.choice_metadata.get('packet_sha256')
                    and before.action_version==result.action_version==POLICY_VERSION and src.page=='REWARD_UNVERIFIED'
                    and src.state.vector[:322]==raw.state.vector[:322] and inner._core._current.state.vector==raw.state.vector,'Wrong input/reward binding')
            v=raw.state.vector;old=before.state.vector
            require(v[:10]==(59,66,99,0,1,20,2,0,10,0) and v[22]==14 and v[1763]==14
                    and all(old[i:j]==v[i:j] for i,j in ((10,22),(23,322),(706,732),(734,1763),
                        (1764,1769),(1770,2586),(2587,2683),(2748,2968),(3114,3118)))
                    and v[733]==0 and self._source._backend.CARD_IDS[int(v[732])-1] in CURSES,
                    'Wrong permanent curse, unexpected second cost, or unrelated pre-choice effect')
            offered=checked_rows(raw,self._source._backend,origin)
            paid=list(old)
            paid[22]=paid[1763]=14
            paid[732:734]=v[732:734]
            # A newly added regular curse has no permanent misc counter. Prior known public slots remain valid.
            leg._blessing=replace(self._bound,state=replace(self._bound.state,vector=tuple(paid)))
            leg._pending_exit=None
            paid[6]=10;paid[9]=0;paid[322:706]=offered+[0]*(384-len(offered));paid[1769]=3
            paid[2683:2748]=[2]+[0]*64;paid[2968:3114]=[1]+[0]*145
            return self._sync(leg._cost_projection(leg._version(page(src,OFFER,paid,{110,111,112,177}))),None)

class CursedEngine(CursedRareMixin,PolicyEngine):
    def __init__(self):
        super().__init__()
        bind_rules(self)

def make_session(backing=None):
    from .mask import CurseMaskSession
    engine=CursedEngine() if backing is None else backing
    require(isinstance(engine,CursedRareMixin),'Missing curse-paid reward provider')
    return CurseMaskSession(ordinary_session(engine))
