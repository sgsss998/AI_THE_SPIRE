"""Directly bind a single ordinary monster reward bundle to its actual items and inventory."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import RewardSession,Unsupported,require
from experiments.reward_relic_scope.session import _OrdinaryRewardControls,ScopedRewardUI
from experiments.reward_discard193.session import DiscardReward
from experiments.reward_mask_parity193 import session as masks
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..event_results import session as events

ALLOWED={events.relic_id(k) for k in (
    'RING_OF_THE_SNAKE','ASTROLABE','PANDORAS_BOX','MAW_BANK','TINGSHA','SHOVEL','GIRYA','TOUGH_BANDAGES',
    'STRAWBERRY','GINGER','MANGO','NUNCHAKU','THE_COURIER','BLACK_STAR','GOLDEN_IDOL','MEAT_ON_THE_BONE',
    'RUNIC_DOME','SOZU','PHILOSOPHERS_STONE','PEACE_PIPE','VELVET_CHOKER','LANTERN','BAG_OF_PREPARATION',
    'WARPED_TONGS','NEOWS_LAMENT','DREAM_CATCHER','TOY_ORNITHOPTER','CERAMIC_FISH','ART_OF_WAR','BRONZE_SCALES',
    'RUNIC_PYRAMID','BUSTED_CROWN','JUZU_BRACELET','ECTOPLASM','THE_BOOT','SNECKO_EYE','FUSION_HAMMER',
    'CULTIST_HEADPIECE','WRIST_BLADE','AKABEKO','POTION_BELT','STONE_CALENDAR','POCKETWATCH','SACRED_BARK',
    'PAPER_KRANE','ANCHOR','BLACK_BLOOD','ENCHIRIDION','LETTER_OPENER','CALLING_BELL','TINY_HOUSE','BLUE_CANDLE',
    'HOVERING_KITE','EMPTY_CAGE','ODDLY_SMOOTH_STONE','PRESERVED_INSECT','KUNAI','COFFEE_DRIPPER','OMAMORI',
    'DARKSTONE_PERIAPT','BLOOD_VIAL','REGAL_PILLOW','VAJRA','SMILING_MASK','ORICHALCUM','INCENSE_BURNER',
    'GAMBLING_CHIP','WHITE_BEAST_STATUE','ICE_CREAM','SLAVERS_COLLAR','FOSSILIZED_HELIX','ANCIENT_TEA_SET',
    'WAR_PAINT','CURSED_KEY','TORII','OLD_COIN','SSSERPENT_HEAD','LIZARD_TAIL','CALIPERS','SNECKO_SKULL','WING_BOOTS','SUNDIAL','ETERNAL_FEATHER','HAPPY_FLOWER')}
SOZU=events.relic_id('SOZU')
ECTO=events.relic_id('ECTOPLASM')
BUSTED=events.relic_id('BUSTED_CROWN')
CERAMIC=events.relic_id('CERAMIC_FISH')


def inventory(v):
    rows=events.relics(v)
    return 1<=len(rows)<=40 and len(set(k for k,n in rows))==len(rows) and set(k for k,n in rows)<=ALLOWED


def ended(before,source):
    if before is None or before.done or source.done or before.engine_steps+1!=source.engine_steps:
        return False
    a,b=before.state.vector,source.state.vector
    return (a[3:6]==b[3:6] and a[3]>0 and a[4] in (1,2,3,4) and a[5:10]==(20,9,1,5,0)
            and b[6:10]==(2,0,5,0) and b[0]>0 and a[1]==b[1] and events.deck(a)==events.deck(b)
            and [k for k,_ in events.relics(a)]==[k for k,_ in events.relics(b)] and inventory(b))


class Controls(_OrdinaryRewardControls):
    def __init__(self,provider):
        self.provider=provider
        p=provider.peek()
        self.baseline=tuple(p.base[32:32+2*int(p.base[23])])
        self.last=None
        rows=self._rows(p)
        kinds=[int(r[0]) for r in rows]
        held=dict(events.relics(p.base))
        count=1 if BUSTED in held else 3
        require(kinds.count(1)==count and kinds.count(4)<2 and kinds.count(3)<2 and kinds[-1]==6 and kinds.count(6)==1,
                'Partial, fleeing, multi-bundle or special monster reward')
        require(4 not in kinds or ECTO not in held,'Ectoplasm gold purchase needs a separate receipt')
        self._raw(p)

    def _rows(self,p):
        b=p.base
        raw=self.provider.backend._current
        meta=raw.choice_metadata
        require(raw.packet_sha256==meta['packet_sha256'] and len(raw.packet_sha256)==64 and raw.raw_base==b and
                raw.engine_steps==p.step_count and b[5:10]==(20,2,0,5,0) and not p.event and b[31]==1
                and 0<=b[16]<=5 and 0<b[22]<96 and inventory(b) and event_ids(b)==self.baseline,
                'Ordinary reward source or carried inventory changed')
        parsed=[]
        for i,x in enumerate(meta['choices']):
            j=322+6*i
            r=b[j:j+6];ref=x['source_ref']
            defs={1:'CARD',3:'POTION',4:'GOLD',6:'SKIP'}
            require(r[0] in defs and x['kind_name']==defs[r[0]] and x['kind']==r[0] and x['described'] and
                    x['slot']==ref['public_slot']==i and ref['container']=='displayed_reward_actions' and ref['base_offset']==j
                    and x['sim_action']==81+i and x['parameters']==r[1:5] and r[5]==p.mask146[81+i]==x['legal']
                    and r[3:5]==(0,0),'Unverified ordinary reward item or slot')
            if r[0]==1:
                label=x['card_identity'];idx=int(r[1])-1;backend=self.provider.backend._backend
                require(label['enum_id']==idx and label['native_id']==backend.CARD_IDS[idx] and label['observation_id']==r[1]
                        and events.TYPES[str(idx)] in ('SKILL','ATTACK','POWER'),'Wrong offered card identity')
            parsed.append(r)
        require(1<=len(parsed)<=7 and not any(b[322+6*len(parsed):706]) and not any(p.mask146[81+len(parsed):]),
                'Additional ordinary reward item is unbound')
        return parsed

    def _raw(self,p):
        self._rows(p)
        self.last=p
        raw=list(p.base)
        raw[23]=0;raw[32:112]=[0]*80
        return replace(p,base=tuple(raw),relic_ids=())


def event_ids(v):
    return tuple(v[32:32+2*int(v[23])])


class MonsterReward(ScopedRewardUI):
    def __init__(self,provider):
        self.checked=Controls(provider)
        RewardSession.__init__(self,self.checked)

    def _check_receipt(self,kind,eid,before,after):
        v,w=before.base,after.base
        held=dict(zip(self.checked.baseline[::2],self.checked.baseline[1::2]))
        if kind=='card' and CERAMIC in held and ECTO not in held:
            adjusted=list(v);adjusted[2]+=9
            before=replace(before,base=tuple(adjusted))
        require(w[:2]==v[:2] and w[3:16]==v[3:16], 'Reward unexpectedly changed health, depth or capacity')
        super()._check_receipt(kind,eid,before,after)

    def _publish(self):
        super()._publish()
        if SOZU not in self.checked.baseline[::2]:
            return
        frame=self._frame
        rows=list(frame.policy.base1761)
        allowed=list(frame.policy.mask189)
        unknown=set(frame.policy.unknown_actions)
        for i,(kind,_) in list(self._actions.items()):
            if kind=='potion':
                del self._actions[i]
                rows[327+6*(i-110)]=0
                allowed[i]=0
                unknown.add(i)
        self._frame=replace(frame,policy=replace(frame.policy,base1761=tuple(rows),mask189=tuple(allowed),unknown_actions=tuple(sorted(unknown))))


class MonsterDiscard(DiscardReward):
    _bindings=_local_dependencies(DiscardReward._bindings,allowed_inventory=inventory)


class OrdinaryMonsterRewardMixin:
    def _capture(self,source):
        before=self._prior
        out=super()._capture(source)
        if out.page=='REWARD_UNVERIFIED' and self._reward is None and ended(before,source):
            try:
                self._reward=MonsterDiscard(MonsterReward(self._provider),self._delegate)
            except Unsupported:
                return out
            return super()._capture(source)
        return out
