"""Public legality for verified normal postcombat pages of the S3118/A193 runtime."""
from dataclasses import dataclass,replace
from threading import RLock

from experiments.common_relic193.rules import relic_id
from experiments.reward_relic_scope.session import NAMES as REVIEWED_RELIC_NAMES
from silent_env.action193 import ACTION_COUNT,POLICY_VERSION,choice_action
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError

PAGES={'COMBAT_REWARD':2,'CARD_REWARD':10}
POTIONS=schema()['enums']['Potion']
POTION_IDS=frozenset(n+1 for k,n in POTIONS.items() if k not in {'INVALID','EMPTY_POTION_SLOT'})
OUTSIDE=frozenset(POTIONS[k]+1 for k in ('BLOOD_POTION','FRUIT_JUICE','ENTROPIC_BREW'))
RING=relic_id('RING_OF_THE_SNAKE')
# Each layout was previously admitted into the same simple, ordinary reward flow.
SCOPE=frozenset(relic_id(k) for k in (*REVIEWED_RELIC_NAMES,'WHETSTONE','SMILING_MASK','AKABEKO','REGAL_PILLOW',
                                      'CALIPERS','NUNCHAKU','EMPTY_CAGE','PHILOSOPHERS_STONE'))
SCREENS=('native_reward_legal_oracle_partial','inventory_or_claim_actions_unverified')
@dataclass(frozen=True)
class Legality:
    game_mask:tuple
    executable_mask:tuple
    complete_execution:bool

def mask(actions):
    return tuple(i in actions for i in range(ACTION_COUNT))

def combat_source(f):
    return f is not None and not f.done and f.page=='DELEGATED' and f.state.vector[4:10]==(1,20,9,1,5,0)

def allowed_inventory(v):
    n=v[23]
    if n not in (0,1,2) or any(v[32+2*int(n):112]):
        return False
    held=v[32:32+2*int(n):2]
    if any(wire<=0 or wire!=int(wire) for wire in held):
        return False
    return len(held)==n and (not held or tuple(held)==(RING,) or
        (len(held)==1 and held[0] in SCOPE) or (len(held)==2 and held[0]==RING and held[1] in SCOPE))

def project(frame):
    v=frame.state.vector
    if (frame.done or frame.action_version!=POLICY_VERSION or len(v)!=3118 or len(frame.supported_actions)!=ACTION_COUNT
        or frame.page not in PAGES or v[3]<=0 or v[4:10]!=(1,20,PAGES[frame.page],0,5,0)
        or v[1697]!=2 or v[16]!=2 or any(v[19:22]) or not allowed_inventory(v)
        or not 0<v[22]<96 or v[22]!=int(v[22])
        or any(v[j]!=int(v[j]) or (v[j] and v[j] not in POTION_IDS) for j in (17,18))):
        return None
    rows=[tuple(v[k:k+6]) for k in range(322,706,6)]
    n=v[1769]
    if n!=int(n) or not 0<=n<=5:return None
    n=int(n)
    buttons={choice_action(j) for j in range(n)}
    visible=rows[:n];memory=[r for r in rows[n:] if any(r)]
    if any(r[-1]!=1 for r in visible):return None
    if frame.page=='CARD_REWARD':
        if not 1<=n<=5 or memory or any(x[0]!=1 or x[1]<=0 or x[2] not in (0,1) or x[3:]!=(0,0,1) for x in visible):
            return None
        buttons.add(177)
    else:
        # Recovered gold and normal gold are real, separate, clickable awards.
        # The validated backing exposes an origin marker only on the first recovered row.
        standard=visible
        if len(visible)>=2 and visible[0][0]==visible[1][0]==4:
            stolen=visible[0]
            if stolen[1]<=0 or stolen[1]!=int(stolen[1]) or stolen[2:]!=(1,0,0,1):return None
            standard=visible[1:]
        kinds=[x[0] for x in standard]
        if kinds!=[k for k in (4,3,15) if k in kinds]:return None
        for x in standard:
            if x[0]==15:
                if x!=(15,0,0,0,0,1):return None
            elif x[1]!=int(x[1]) or x[1]<=0 or x[2:]!=(0,0,0,1):return None
            elif x[0]==3 and (x[1] not in POTION_IDS or all(v[17:19])):return None
        if memory and (15 not in kinds or len(memory)>5 or rows[n:n+len(memory)]!=memory or
                     any(x[0]!=1 or x[1]<=0 or x[2] not in (0,1) or x[3:]!=(0,1,0) for x in memory)):
            return None
        buttons.add(171)
    for j,item in enumerate(v[17:19]):
        if item:
            buttons.add(105+j)
            if item in OUTSIDE:buttons.add(70+j)
    actual=mask(buttons)
    if any(a and not b for a,b in zip(frame.supported_actions,actual)):return None
    if frame.policy_mask is not None and frame.policy_mask!=actual:return None
    return Legality(actual,frame.supported_actions,actual==frame.supported_actions)

class RewardMaskSession:
    def __init__(self,delegate=None):
        if delegate is None:
            from experiments.ordinary_reward_inventory193.session import make_session
            delegate=make_session()
        self.delegate=delegate;self._lock=RLock();self._frame=None;self._active=False;self._proof=None
    def __getattr__(self,name):
        return getattr(self.delegate,name)
    def _publish(self,frame,ordinary):
        self._active=ordinary and frame.page in PAGES
        self._proof=project(frame) if self._active else None
        if self._proof is not None:
            gaps=tuple(g for g in frame.action_gaps if g not in SCREENS)
            if not self._proof.complete_execution:gaps+=('real_reward_inventory_actions_lack_verified_transitions',)
            frame=replace(frame,policy_mask=self._proof.game_mask if self._proof.complete_execution else None,action_gaps=gaps)
        self._frame=frame
        return frame
    def reset(self,seed,**kw):
        with self._lock:
            self._frame=None;self._proof=None;self._normal=kw.get('ascension',20)==20 and kw.get('final_act',True) is True
            return self._publish(self.delegate.reset(seed,**kw),False)
    def reset_fixture(self,request):
        with self._lock:
            self._frame=None;self._proof=None;self._normal=False
            return self._publish(self.delegate.reset_fixture(request),False)
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            if self._frame is None or self._frame.frame_id!=frame_id:raise StaleFrameError('Use the current reward frame')
            prior=self._frame
            new=self.delegate.step(action_id,frame_id=frame_id,action_version=action_version)
            after_victory=(combat_source(prior) and new.engine_steps==prior.engine_steps+1 and
                           prior.state.vector[3:6]==new.state.vector[3:6])
            return self._publish(new,self._normal and (self._active or after_victory))
    def reward_legality(self,*,frame_id):
        with self._lock:
            if self._frame is None or self._frame.frame_id!=frame_id:raise StaleFrameError('Requested a stale reward mask')
            return self._proof
    def real_action_mask(self,*,frame_id):
        with self._lock:
            p=self.reward_legality(frame_id=frame_id)
            if p is not None:return p.game_mask
            prior=getattr(self.delegate,'real_action_mask',None)
            return prior(frame_id=frame_id) if prior is not None else None

def make_session(backing=None):
    from experiments.ordinary_reward_inventory193.session import make_session as frozen
    return RewardMaskSession(frozen(backing))
