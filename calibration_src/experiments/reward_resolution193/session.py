"""Expose the three visible paid Neow rare cards from their current bound engine choice."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from experiments.common_relic193.rules import START,relic_id
from experiments.policy_neow_cards.session import OFFER,page,require
from experiments.stolen_gold193.session import GoldEngine
from silent_env.action193 import POLICY_VERSION

HERE=Path(__file__).resolve().parent
POOL_PIN='caa7e5ac8d75a3cab0a0d43902c73fceff0f885d86c717207f2ea9ec465ed329'
RING=relic_id('RING_OF_THE_SNAKE')

@lru_cache
def pools():
    data=(HERE/'RETAIL_POOLS.json').read_bytes()
    require(sha256(data).hexdigest()==POOL_PIN,'Unrecognized retail rare-card inventory')
    return json.loads(data)['rare']

def costs(before,aid):
    v=before.state.vector
    if (before.page!='NEOW_OFFERS' or aid!=112 or before.engine_steps!=0 or v[:10]!=(59,66,99,0,1,20,1,0,10,6)
            or v[16:24]!=(2,0,0,0,0,0,13,1) or v[32:112]!=(RING,0)+(0,)*78 or v[1769]!=4
            or v[706:732:2]!=START or any(v[707:732:2])):return None
    typ,bonus,draw,z1,z2,ok=v[334:340]
    if (typ,z1,z2,ok)!=(9,0,0,1) or bonus not in (12,15) or draw not in (3,4,6):return None
    return ('COLORLESS' if bonus==12 else 'GREEN',{3:(59,60,99),4:(59,66,0),6:(44,66,99)}[draw])

def checked_rows(raw,backend,source):
    choices=raw.choice_metadata['choices'];v=raw.raw_base
    require(len(choices)==4 and {i for i,b in enumerate(raw.backend_mask) if b}=={81,82,83,84}
            and not any(v[346:706]),'Unexpected items among three rare offers')
    seen=set();rows=[]
    for i,r in enumerate(choices):
        row=v[322+6*i:328+6*i];ref=r['source_ref']
        require(r['slot']==ref['public_slot']==i and ref['base_offset']==322+i*6 and ref['container']=='displayed_reward_actions'
                and r['sim_action']==81+i and r['described'] and r['legal'] and row[1:5]==r['parameters'],'Unbound reward row')
        if i==3:
            require(r['kind_name']=='SKIP' and row==(6,0,0,0,0,1),'Skip action missing')
            continue
        cid=r['card_identity'];key=cid['observation_id'];native=cid['native_id']
        require(row==(1,key,0,0,0,1) and cid['enum_id']==key-1 and r['kind_name']=='CARD' and 1<=key<=len(backend.CARD_IDS)
                and backend.CARD_IDS[key-1]==native and native in pools()[source] and native not in seen,'Wrong rare card, color, identity or duplicate')
        seen.add(native);rows.extend(row)
    return rows

class PaidCardsMixin:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            before=self._current
            origin=costs(before,action_id) if before is not None else None
            result=super().step(action_id,frame_id=frame_id,action_version=action_version)
            if not origin or result.page!='REWARD_UNVERIFIED':return result
            raw=self._raw;leg=self._legacy;inner=self._inner;src=leg._source
            require(raw is self._source._current and leg._current is self._bound and src is inner._current and not raw.done
                    and raw.engine_steps==src.engine_steps==result.engine_steps==self._source._env.steps==1
                    and raw.packet_sha256==raw.choice_metadata.get('packet_sha256') and len(raw.packet_sha256)==64
                    and before.action_version==result.action_version==POLICY_VERSION and src.page=='REWARD_UNVERIFIED'
                    and src.state.vector[:322]==raw.state.vector[:322] and inner._core._current.state.vector==raw.state.vector,'Neow paid card offer lost its origin')
            color,resources=origin;v=raw.state.vector
            paid=list(before.state.vector);paid[:3]=resources
            require(v[:10]==(*resources,0,1,20,2,0,10,0) and all(tuple(paid[a:b])==v[a:b] for a,b in
                    ((10,322),(706,1769),(1770,2683),(2748,2968),(3114,3118))),'Unexpected cost, card or other public effect')
            offered=checked_rows(raw,self._source._backend,color)
            # The legacy pick/skip implementation pays out against the same Env, and validates its new permanent deck.
            # Its private baseline therefore starts with the already paid resources and original Neow dialog.
            leg._blessing=replace(self._bound,state=replace(self._bound.state,vector=tuple(paid)))
            leg._pending_exit=None
            paid[6]=10;paid[9]=0;paid[322:706]=offered+[0]*(384-len(offered));paid[1769]=3
            paid[2683:2748]=[2]+[0]*64;paid[2968:3114]=[1]+[0]*145
            f=leg._cost_projection(leg._version(page(src,OFFER,paid,{110,111,112,177})))
            return self._sync(f,None)

class PaidCardsEngine(PaidCardsMixin,GoldEngine):
    pass

def make_session(engine=None):
    from silent_env.silent_a20 import make_session as upstream
    return upstream(PaidCardsEngine() if engine is None else engine)
