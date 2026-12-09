"""Ordinary combat loot for audited relics without effects on these particular claims."""
from dataclasses import replace
from experiments.common_relic193.rules import relic_id
from experiments.reward_relic_scope.session import ScopedRewardUI,_OrdinaryRewardControls
from experiments.reward_ui_adapter.adapter import RewardSession,Unsupported,require
from experiments.stolen_gold193.session import GoldSetup,GoldMaskSession
from experiments.reward_mask_parity193.session import project,SCREENS
from .frozen import Frozen

RING=relic_id('RING_OF_THE_SNAKE')
STATIC_NAMES=('CURSED_KEY','RUNIC_PYRAMID','GREMLIN_VISAGE','NINJA_SCROLL','BAG_OF_MARBLES','ANCIENT_TEA_SET',
              'PRESERVED_INSECT','ANCHOR','BLOOD_VIAL','COFFEE_DRIPPER','HOVERING_KITE','RING_OF_THE_SNAKE')
LIMITS={**{relic_id(n):(0,0) for n in STATIC_NAMES},relic_id('PEN_NIB'):(1,10),relic_id('TINY_CHEST'):(1,4),
        relic_id('OMAMORI'):(1,3),relic_id('HAPPY_FLOWER'):(1,3)}
NIB=relic_id('PEN_NIB')

def inventory(v):
    n=v[23]
    if n not in (1,2) or any(v[32+int(n)*2:112]):return None
    rows=v[32:32+int(n)*2]
    if (len(set(rows[::2]))!=n or set(rows[::2]) <= {RING,relic_id('COFFEE_DRIPPER'),relic_id('HOVERING_KITE')}):return None
    for key,number in zip(rows[::2],rows[1::2]):
        if key not in LIMITS or number!=int(number) or not LIMITS[key][0]<=number<=LIMITS[key][1]:return None
    return rows

def ordinary(before,after):
    if before is None or before.done or after.done or before.engine_steps+1!=after.engine_steps:return False
    a,b=before.state.vector,after.state.vector
    if (a[3]<=0 or a[4:10]!=(1,20,9,1,5,0) or b[4:10]!=(1,20,2,0,5,0) or a[:6]!=b[:6]
            or a[10:26]!=b[10:26] or a[706:898]!=b[706:898] or a[16]!=2):return False
    old,new=inventory(a),inventory(b)
    if not old or not new or old[::2]!=new[::2]:return False
    # Only Pen Nib can tick on the fatal attack. Reward collection itself cannot move that counter.
    return all(x==y or (rid==NIB and y==x%10+1) for rid,x,y in zip(old[::2],old[1::2],new[1::2]))

class Controls(_OrdinaryRewardControls):
    def __init__(self,p):
        self.provider=p;pkt=p.peek();self.baseline=inventory(pkt.base);self.last=None
        rows=[pkt.base[i:i+6] for i in range(322,706,6) if any(pkt.base[i:i+6])]
        require([r[0] for r in rows] in ([4,1,1,1,6],[4,1,1,1,3,6]),'Expected a standard single-gold, three-card victory bundle')
        self._raw(pkt)
    def _raw(self,p):
        v=p.base;r=self.baseline
        require(r and inventory(v)==r and v[3]>0 and v[4:10]==(1,20,2,0,5,0) and not p.event,
                'Unreviewed reward screen or changing relic state')
        require(p.relic_ids==tuple('Ring of the Snake' if k==RING else f'other:{int(k)-1}' for k in r[::2]),'Unbound relic identity')
        # Omamori intercepts curses during the obtain effect. Limit ordinary offers to actual non-curse combat cards.
        raw=self.provider.backend._current
        choices=raw.choice_metadata['choices']
        require(raw.packet_sha256==raw.choice_metadata['packet_sha256'] and len(raw.packet_sha256)==64 and
                raw.engine_steps==p.step_count and raw.raw_base==v and len(choices)==sum(any(v[j:j+6]) for j in range(322,706,6)),
                'Visible reward packet lost its current backing choices')
        for i,row in enumerate(choices):
            coords=v[322+6*i:328+6*i];ref=row['source_ref']
            require(ref['container']=='displayed_reward_actions' and ref['public_slot']==row['slot']==i and
                    ref['base_offset']==322+6*i and row['sim_action']==81+i and row['described'] and
                    row['kind_name']=={1:'CARD',3:'POTION',4:'GOLD',6:'SKIP'}.get(coords[0]) and
                    row['parameters']==coords[1:5] and bool(coords[5])==row['legal']==bool(p.mask146[81+i]),
                    'Mismatched monetary, potion, card or exit target')
            if row['kind_name']!='CARD':continue
            ident=row['card_identity'];wire=ident['observation_id']
            backend=self.provider.backend._backend
            require(ident['enum_id']==wire-1 and 0<=wire-1<len(backend.CARD_IDS) and backend.CARD_IDS[wire-1]==ident['native_id']
                    and v[322+6*i:325+6*i]==(1,wire,row['parameters'][1]) and row['source_ref']['public_slot']==i
                    and row['source_ref']['container']=='displayed_reward_actions' and row['sim_action']==81+i
                    and not backend.CARD_FACTS[0,wire-1,6] and not backend.CARD_FACTS[0,wire-1,7],'Unverified card choice')
        self.last=p;plain=list(v);plain[23]=0;plain[32:112]=[0]*80
        return replace(p,base=tuple(plain),relic_ids=())

class Page(ScopedRewardUI):
    def __init__(self,p):
        self.checked=Controls(p)
        RewardSession.__init__(self,self.checked)

class LootSetupMixin:
    def _capture(self,source):
        if self._ordinary_run and self._reward is None and ordinary(self._prior,source):
            try:self._reward=Page(self._provider)
            except Unsupported:pass
        return super()._capture(source)
class LootSetup(LootSetupMixin,GoldSetup):
    pass

class LootEngine(Frozen):
    setup_class=LootSetup

class LootMaskSession(GoldMaskSession):
    def _publish(self,f,ordinary):
        f=super()._publish(f,ordinary)
        if self._proof or not self._active or not inventory(f.state.vector):return f
        # The independent native rule for standard card / potion / gold controls can be applied
        # if the actual entire inventory has been certified inert for this ordinary victory page.
        v=list(f.state.vector);v[23]=0;v[32:112]=[0]*80
        proof=project(replace(f,state=replace(f.state,vector=tuple(v))))
        if proof is None:return f
        self._proof=proof;gaps=tuple(g for g in f.action_gaps if g not in SCREENS)
        if not proof.complete_execution:gaps+=('real_reward_inventory_actions_lack_verified_transitions',)
        self._frame=replace(f,policy_mask=proof.game_mask if proof.complete_execution else None,action_gaps=gaps)
        return self._frame

def make_session(e=None):
    from silent_env.silent_a20 import CurrentLegalitySession,bind_death_settlement,CurrentPolicySession,EventSession
    return CurrentLegalitySession(LootMaskSession(bind_death_settlement(CurrentPolicySession(EventSession(e or LootEngine())))))
