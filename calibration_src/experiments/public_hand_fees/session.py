"""Model-only hand cost icons. The 1761-value storage wire and old interfaces stay versioned separately."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from experiments.policy_event_integration.session import load_extension
from experiments.public_card_attributes_v3.attributes import Attributes, decode, project_native_hand_card
from experiments.neow_black_star.session import CompactPolicySession as PreviousSession
from silent_env.interface import InterfaceMismatch

SUFFIX = "+public-hand-cost-icons-v1"
HAND, ROW, ATTR, N = 1253, 6, 1774, 10
BUILD = Path(__file__).resolve().parent/"build/81e0867a-5c51-4a94-95e3-fc0a1cd27667/BUILD.json"
FINGERPRINT = "7f8727395876f1d10cd8f7e89a7012d6f7403c9d6efdc6ced4d22e4d4e5fb784"


def require(condition,message):
    if not condition:
        raise InterfaceMismatch(message)


@lru_cache(maxsize=1)
def renderer():
    return load_extension(BUILD,FINGERPRINT)


def combine(previous,shown):
    """Combine the current icon with independent prior knowledge; a shown 0 says nothing about its cause."""
    for field in ("combat_cost","free_once"):
        a,b=getattr(previous,field),getattr(shown,field)
        require(a is None or b is None or a==b,"Visible hand icon conflicts with known "+field)
    return Attributes(combat_cost=previous.combat_cost if shown.combat_cost is None else shown.combat_cost,
                      displayed_cost=shown.displayed_cost,special_data=previous.special_data,
                      free_once=previous.free_once if shown.free_once is None else shown.free_once)


def from_icon(token):
    if token is None:
        return Attributes()
    if token=="X":
        return Attributes(combat_cost=-1,displayed_cost=-1)
    require(type(token) is str and token.isascii() and token.isdecimal()
            and str(int(token))==token and int(token)<=127,"Unsupported visible fee")
    cost=int(token)
    return Attributes(displayed_cost=cost,free_once=False if cost>0 else None)


def read_attrs(values,offset):
    wire=values[offset:offset+4]
    require(all(type(x) in (int,float) and x==int(x) for x in wire),"Nonintegral attribute wire")
    return decode([int(x) for x in wire])


def project_hand(vector,faces):
    """Each face is in public backing-slot coordinates shared with the hand/cost rows."""
    require(len(vector)==3118,"Expected S3118")
    data=list(vector)
    count=int(data[903])
    require(0<=count<=N and count==data[903] and len(faces)==count,"Mismatched public hand size")
    require(data[ATTR] in (0,2) and (data[ATTR]==2 or not any(data[ATTR+1:ATTR+41])),
            "Unrecognized prior hand attribute encoding")
    for i,(card,up,token) in enumerate(faces):
        b=HAND+ROW*i;d=ATTR+1+4*i
        require((card,int(up))==tuple(data[b:b+2]) and card>0,"Different hand occurrence")
        old=read_attrs(data,d)
        info=combine(old,from_icon(token))
        data[d:d+4]=info.encode()
        data[b+2]=info.displayed_cost if info.displayed_cost is not None else 0
    if any(t is not None for _,_,t in faces):
        data[ATTR]=2
    require(all(data[HAND+ROW*i]==0 for i in range(count,N)),"Nonempty hand padding")
    return tuple(data)


def native_icon_cost(card,observation,slot):
    """Native projection reads the independent visible icon; hidden cost/instance fields are excluded."""
    minimal={k:card[k] for k in ("id","times_upgraded","public_cost") if k in card}
    return decode(project_native_hand_card(minimal,observation_id=observation,slot=slot)['slots'])


def displayed_cost(state,slot):
    """Verified consumer. The same offset in an earlier ABI meant raw cost-for-turn."""
    require(state.state_version.endswith(SUFFIX),"This decoder requires the visible hand-cost ABI")
    require(type(slot) is int and 0<=slot<int(state.vector[903]),"Expected an occupied hand slot")
    pos=ATTR+1+4*slot
    row=read_attrs(state.vector,pos)
    require(state.vector[HAND+ROW*slot+2]==(row.displayed_cost if row.displayed_cost is not None else 0),
            "Hand and supplemental cost disagree")
    return row.displayed_cost


class PublicHandFeeMixin:
    """Install as the first base of a v6/v7 model facade. Step execution still uses its original Env."""
    def _cost_projection(self,frame):
        state=frame.state
        version=state.state_version
        if version.endswith(SUFFIX):
            return frame
        values=state.vector
        if values[7] and values[903]>0:
            inner=self._delegate
            backend=inner._core._session
            current=backend._current
            require(frame is self._current and self._source is inner._current and current is not None
                    and frame.engine_steps==current.engine_steps,"Changed hand/engine frame")
            count=int(values[903])
            base=current.raw_base
            require(base[903]==count and all(values[HAND+ROW*i:HAND+ROW*i+2]==base[HAND+ROW*i:HAND+ROW*i+2]
                                            for i in range(count)),"Different published and backing hands")
            normal=(frame.page=="DELEGATED" and not frame.done and values[6]==9
                    and current.choice_metadata['selection']['input_state']==1)
            if normal:
                # The simulator presents a face-up, seen, unlocked stable hand. It has no animated GUI.
                faces=renderer().faces(backend._env,frame.engine_steps)
            else:
                faces=[(int(values[HAND+ROW*i]),bool(values[HAND+ROW*i+1]),None) for i in range(count)]
            values=project_hand(values,faces)
        self._current=replace(frame,state=replace(state,vector=values,state_version=version+SUFFIX))
        return self._current

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            return self._cost_projection(super().reset(seed,ascension=ascension,final_act=final_act))

    def reset_fixture(self,request):
        with self._lock:
            return self._cost_projection(super().reset_fixture(request))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            return self._cost_projection(super().step(action_id,frame_id=frame_id,action_version=action_version))


class CompactPolicySession(PublicHandFeeMixin,PreviousSession):
    pass
