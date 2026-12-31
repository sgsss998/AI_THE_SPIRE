"""Represent the direct card picker after Dream Catcher heals the player at a campfire."""
from numbers import Integral
from experiments.policy_neow_cards.session import require
from experiments.reward_mask_parity193.session import OUTSIDE
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION, choice_action
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from ..event_results.session import deck, relic_id, relics

DONE="REST_COMPLETE"
DREAM,PILLOW,BOWL,CERAMIC,ECTO,MARK,FLOWER,QUESTION,CROWN=(
    relic_id(name) for name in ("DREAM_CATCHER","REGAL_PILLOW","SINGING_BOWL","CERAMIC_FISH","ECTOPLASM",
                               "MARK_OF_THE_BLOOM","MAGIC_FLOWER","QUESTION_CARD","BUSTED_CROWN"))


def entered(before,after,aid):
    if before is None or not isinstance(aid,Integral) or not 110<=aid<120 or after.page!="REWARD_UNVERIFIED":
        return False
    v,w=before.state.vector,after.state.vector
    row=322+6*(aid-110)
    carried=dict(relics(v))
    if (v[6:10]!=(7,0,2,0) or w[6:10]!=(2,0,2,0) or v[row:row+6]!=(10,0,0,0,0,1)
            or DREAM not in carried or {MARK,FLOWER,BOWL}.intersection(carried)):
        return False
    healed=min(v[1],v[0]+int(v[1])*3//10+15*int(PILLOW in carried))
    return (after.engine_steps==before.engine_steps+1 and w[0]==healed and v[1:6]==w[1:6]
            and v[12:26]==w[12:26] and v[32:112]==w[32:112] and v[706:898]==w[706:898])


def options(engine,frame):
    raw=engine._raw
    if raw is not engine._source._current or raw.engine_steps!=frame.engine_steps or raw.packet_sha256!=raw.choice_metadata.get("packet_sha256"):
        return None
    rows=raw.choice_metadata["choices"]
    choices={}
    for j,row in enumerate(rows):
        cell=raw.raw_base[322+6*j:328+6*j]
        if (not row["described"] or not row["legal"] or not raw.backend_mask[81+j] or row["sim_action"]!=81+j
                or row["source_ref"]["public_slot"]!=j or row["source_ref"]["container"]!="displayed_reward_actions"
                or row["parameters"]!=cell[1:5]):
            return None
        if j==len(rows)-1 and cell==(6,0,0,0,0,1):
            choices[171]=81+j
        elif (cell[0]==1 and cell[2] in (0,1) and cell[3:]==(0,0,1) and row["card_identity"]["native_id"]==
              engine._source._backend.CARD_IDS[int(cell[1])-1]):
            choices[choice_action(j)]=81+j
        else:
            return None
    return choices if 171 in choices and 1<=len(choices)<=6 else None


class RestCardsMixin:
    def _rest_card_view(self,kernel,page,choices):
        raw=self._raw
        self._rest_choices=choices
        self._rest_raw=raw
        self._rest_kernel=kernel
        v=list(kernel.state.vector)
        v[322:706]=[0]*384
        bindings={b.policy_id:b.simulator_id for b in raw.bindings}
        drops={105+i:75+i for i,p in enumerate(v[17:17+int(v[16])]) if p and bindings.get(105+i)==75+i and raw.backend_mask[75+i]}
        self._rest_drop=drops
        allowed=set(drops)
        if page==DONE:
            v[6]=7
            v[1769]=0
            allowed.add(171)
        else:
            v[6]=10
            v[1769]=len(choices)-1
            for a,eid in choices.items():
                if a!=171:
                    j=eid-81
                    v[322+6*j:328+6*j]=raw.raw_base[322+6*j:328+6*j]
                    allowed.add(a)
            allowed.add(177)
        full=all(not p or (105+i in drops and p not in OUTSIDE) for i,p in enumerate(v[17:17+int(v[16])]))
        f=self._remove_publish(kernel,v,page,sorted(allowed),complete=full)
        self._rest_token=f.frame_id
        return f

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current
            if f is None or f.frame_id!=getattr(self,"_rest_token",None):
                after=super().step(action_id,frame_id=frame_id,action_version=action_version)
                if entered(f,after,action_id):
                    choices=options(self,after)
                    held=dict(relics(after.state.vector))
                    count=max(1,3+int(QUESTION in held)-2*int(CROWN in held))
                    if choices and len(choices)==count+1:
                        return self._rest_card_view(after,"CARD_REWARD",choices)
                return after
            raw=self._raw
            if frame_id!=f.frame_id or raw is not self._rest_raw or self._source._current is not raw or self._source._env.steps!=raw.engine_steps:
                raise StaleFrameError("The Dream Catcher decision expired")
            if action_version!=POLICY_VERSION:
                raise InterfaceMismatch("Expected the current A193 interface")
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<ACTION_COUNT or not f.supported_actions[action_id]:
                raise UnverifiedSemanticsError("Unavailable Dream Catcher choice")
            if action_id==177:
                return self._rest_card_view(self._rest_kernel,DONE,self._rest_choices)
            eid=(self._rest_drop|self._rest_choices)[action_id]
            require(self._source._env.is_valid(eid) and self._source._env.step(eid),"Dream Catcher input failed")
            new,kernel=self._refresh(raw,eid)
            a,b=raw.raw_base,new.raw_base
            require(new.engine_steps==raw.engine_steps+1 and a[:2]==b[:2] and a[3:6]==b[3:6] and a[32:112]==b[32:112],
                    "Dream Catcher changed unrelated resources")
            if action_id==171:
                require(b[6]==5 and a[2]==b[2] and a[16:26]==b[16:26] and a[706:898]==b[706:898],"Campfire exit changed inventory")
                return kernel
            physical=options(self,kernel)
            require(physical is not None,"Dream Catcher reward rows disappeared")
            if action_id in self._rest_drop:
                slot=17+action_id-105
                require(a[slot] and not b[slot] and a[:slot]==b[:slot] and a[slot+1:112]==b[slot+1:112]
                        and a[322:898]==b[322:898] and physical==self._rest_choices,"Discarding a potion changed the campfire cards")
                return self._rest_card_view(kernel,f.page,physical)
            j=322+6*(eid-81)
            carried=dict(relics(a))
            require(physical=={171:81} and deck(b)==deck(a)+(tuple(a[j+1:j+3]),) and a[16:22]==b[16:22]
                    and b[2]==a[2]+9*int(CERAMIC in carried and ECTO not in carried),"Incorrect Dream Catcher card or gold")
            return self._rest_card_view(kernel,DONE,physical)
