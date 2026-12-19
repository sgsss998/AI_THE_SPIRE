"""At a fatal Sentry turn, only earlier actors have replaced their queued move; the intent icons stay."""
from dataclasses import replace
from threading import RLock
from ..death_family import session as combat
from ..event_results.session import relic_id
from ..terminal_intent.session import LOSS

SENTRY=combat.MONSTERS["SENTRY"]+1
INTENT=combat.schema()["enums"]["Intent"]
ATTACK,DEBUFF=(INTENT[k]+1 for k in ("ATTACK","DEBUFF"))
PASSIVE={relic_id(n) for n in ("RING_OF_THE_SNAKE","OMAMORI")}
ROWS=(993,1045,1097)


def close_turn(before,action,after):
    if before is None or before.done or not after.done or action!=170 or not before.supported_actions[170]:
        return after
    a,b=before.state.vector,after.state.vector
    if (before.engine_steps+1!=after.engine_steps or a[3:10]!=b[3:10] or a[4:9]!=(1,20,9,1,4)
            or a[902]!=b[902] or b[31]!=LOSS or b[0]!=0 or b[900]!=0 or a[0]<=0 or any(after.supported_actions)
            or any(a[1149:1253]) or any(b[1149:1253]) or any(a[17:22]) or a[17:22]!=b[17:22]
            or not {r for r in a[32:112:2] if r}<=PASSIVE or a[32:112]!=b[32:112]):
        return after
    # Only Artifact and Dexterity can be active on the player in this witnessed family.
    if any(a[906:989]) or any(a[991:993]) or a[989:991]!=b[989:991]:
        return after
    remaining=a[0]+a[900]
    fatal=None
    for j,i in enumerate(ROWS):
        if (a[i]!=SENTRY or a[i:i+7]!=b[i:i+7] or a[i+1]<=0 or a[i+4:i+7]!=(0,0,1)
                or a[i+7] not in (ATTACK,DEBUFF) or a[i+7]==b[i+7]
                or {a[i+7],b[i+7]}!={ATTACK,DEBUFF} or a[i+10:i+52]!=b[i+10:i+52]
                or any(a[i+k] for k in range(10,52) if k not in (10,23))):
            return after
        if a[i+7]==DEBUFF:
            if any(a[i+8:i+10]):return after
        elif a[i+8] in (7,10) and a[i+9]==1:
            remaining-=a[i+8]
            if remaining<=0 and fatal is None:fatal=j
        else:return after
    if fatal is None:return after
    values=list(b)
    for j,i in enumerate(ROWS):
        intent,damage,hits=a[i+7:i+10]
        values[i+7:i+10]=[intent,-1 if j<fatal and intent==ATTACK else damage,hits]
    return replace(after,state=replace(after.state,vector=tuple(values)))


class Session:
    def __init__(self,delegate):
        self.delegate=delegate
        self.lock=RLock()
        self.frame=None
    def __getattr__(self,name):return getattr(self.delegate,name)
    def reset(self,*args,**kwargs):
        with self.lock:
            self.frame=self.delegate.reset(*args,**kwargs)
            return self.frame
    def reset_fixture(self,*args,**kwargs):
        with self.lock:
            self.frame=self.delegate.reset_fixture(*args,**kwargs)
            return self.frame
    def step(self,action,*,frame_id,action_version):
        with self.lock:
            following=self.delegate.step(action,frame_id=frame_id,action_version=action_version)
            self.frame=close_turn(self.frame,action,following)
            return self.frame
