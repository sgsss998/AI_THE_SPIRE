"""Ordinary combat rewards after a Silent passive boss-relic swap, including failed gains."""
from dataclasses import replace

from experiments.reward_relic_scope.session import ScopedRewardUI
from experiments.common_relic193.rules import relic_id
from experiments.neow_outcome_frontiers193.session import BOSS
from experiments.reward_relic_scope.session import _OrdinaryRewardControls
from experiments.public_hand_fees.session import SUFFIX
from experiments.reward_ui_adapter.adapter import CARD, GOLD, POTION, EXIT, RewardSession, Unsupported, read_rows, require
from silent_env.resource_event_setup import CurrentEventSetup
from silent_env.silent_a20 import PolicyEngine, make_session as ordinary

CHOKER = relic_id("VELVET_CHOKER")
SOZU = relic_id("SOZU")
ECTOPLASM = relic_id("ECTOPLASM")
CROWN = relic_id("BUSTED_CROWN")


def inventory(v):
    if v[23]!=1 or v[32] not in BOSS or any(v[34:112]) or v[16]!=2:
        return None
    return v[32], v[33]


def victory(before,after):
    if before is None or before.done or after.done or before.engine_steps+1!=after.engine_steps:
        return False
    v,w=before.state.vector,after.state.vector
    a,b=inventory(v),inventory(w)
    if not a or not b or a[0]!=b[0] or b[1]!=0:
        return False
    if a[1]!=0 and not (a[0]==CHOKER and a[1] in range(1,8)):
        return False
    return bool(v[3]>0 and v[4:10]==(1,20,9,1,5,0) and w[4:10]==(1,20,2,0,5,0)
                and v[:6]==w[:6] and v[10:26]==w[10:26] and v[706:898]==w[706:898])


class Controls(_OrdinaryRewardControls):
    def __init__(self,provider):
        self.provider=provider
        packet=provider.peek()
        self.baseline=inventory(packet.base)
        require(self.baseline and self.baseline[1]==0, "Unsettled boss relic")
        parsed=read_rows(self._raw(packet))
        require(len(parsed[GOLD])==1 and 10<=parsed[GOLD][0][1][1]<=20
                and len(parsed[CARD])==(1 if self.baseline[0]==CROWN else 3)
                and len(parsed[POTION])<=1 and len(parsed[EXIT])==1,
                "Expected a single ordinary reward bundle from this fight")

    def _raw(self,packet):
        v=packet.base
        require(v[3]>0 and v[4:10]==(1,20,2,0,5,0) and not packet.event and inventory(v)==self.baseline
                and packet.relic_ids==(f"other:{int(v[32])-1}",),"Unbound boss relic at reward screen")
        src=self.provider.backend
        raw=src._current
        meta=raw.choice_metadata
        require(raw.raw_base==v and raw.engine_steps==packet.step_count and len(raw.packet_sha256)==64
                and meta["packet_sha256"]==raw.packet_sha256,"Unbound combat reward decision")
        rows=meta["choices"]
        require(len(rows)==sum(any(v[i:i+6]) for i in range(322,706,6)), "Incomplete list of reward actions")
        for i,row in enumerate(rows):
            offset=322+6*i
            values=v[offset:offset+6];ref=row["source_ref"]
            require(row["slot"]==ref["public_slot"]==i and ref["container"]=="displayed_reward_actions"
                    and ref["base_offset"]==offset and row["sim_action"]==81+i and row["described"]
                    and bool(values[5])==row["legal"]==bool(packet.mask146[81+i])
                    and values[1:5]==row["parameters"]
                    and row["kind_name"]=={CARD:"CARD",POTION:"POTION",GOLD:"GOLD",EXIT:"SKIP"}.get(values[0]),
                    "Wrong reward row binding")
            if values[0]==CARD:
                ident=row["card_identity"];n=int(values[1])-1
                require(0<=n<len(src._backend.CARD_IDS) and ident["enum_id"]==n
                        and ident["observation_id"]==values[1] and ident["native_id"]==src._backend.CARD_IDS[n]
                        and not src._backend.CARD_FACTS[0,n,6] and not src._backend.CARD_FACTS[0,n,7],
                        "Unexpected ordinary card reward")
        self.last=packet
        common=list(v)
        common[23]=0;common[32:112]=[0]*80
        return replace(packet,base=tuple(common),relic_ids=())


class BossReward(ScopedRewardUI):
    def __init__(self,provider):
        self.checked=Controls(provider)
        RewardSession.__init__(self,self.checked)

    def _check_receipt(self,kind,eid,before,after):
        rid=self.checked.baseline[0]
        if (rid,kind) not in ((ECTOPLASM,"gold"),(SOZU,"potion")):
            super()._check_receipt(kind,eid,before,after)
            return
        category=GOLD if kind=="gold" else POTION
        old,new=read_rows(before),read_rows(after)
        require(len(old[category])==1 and old[category][0][0]==eid and not new[category],
                "Prevented reward was not consumed exactly once")
        for group in (CARD,GOLD,POTION,EXIT):
            if group!=category:
                require([r for _,r in old[group]]==[r for _,r in new[group]],"Other reward changed")
        a,b=before.base,after.base
        require(a[:26]==b[:26] and a[706:898]==b[706:898],
                "Blocked gain changed the wallet, inventory, deck, or game room")


class RewardSetup(CurrentEventSetup):
    def _capture(self,source):
        if self._ordinary_run and self._reward is None and victory(self._prior,source):
            try:
                self._reward=BossReward(self._provider)
            except Unsupported:
                pass
        return super()._capture(source)


class RewardEngine(PolicyEngine):
    setup_class=RewardSetup

    def _sync(self, frame, proof):
        actual=super()._sync(frame,proof)
        version=actual.state.state_version.removesuffix(SUFFIX)+"+candidate-passive-boss-combat-rewards-v1"+SUFFIX
        self._current=replace(actual,state=replace(actual.state,state_version=version))
        return self._current


def make_session(engine=None):
    return ordinary(RewardEngine() if engine is None else engine)
