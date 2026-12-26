"""Project a Neow three-potion opening on the actual A193 environment."""
from dataclasses import replace
from numbers import Integral
from threading import RLock
from uuid import uuid4

from experiments.action193_grid import CompactPolicySession as A193
from experiments.public_hand_fees.session import SUFFIX as FEE_SUFFIX
from silent_env.action193 import ACTION_COUNT,POLICY_VERSION,choice_action,choice_slot
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.observation import schema

PAGE='NEOW_POTION_REWARD'
FEATURE='+neow-potion-reward-v1'
POTIONS=schema()['enums']['Potion']
# The standard Silent pool: 3 green potions, 30 shared. Save IDs are cross-checked with retail code.
SILENT_POTIONS=frozenset(POTIONS[k]+1 for k in (
    'POISON_POTION','CUNNING_POTION','GHOST_IN_A_JAR','BLOCK_POTION','DEXTERITY_POTION','ENERGY_POTION',
    'EXPLOSIVE_POTION','FIRE_POTION','STRENGTH_POTION','SWIFT_POTION','WEAK_POTION','FEAR_POTION',
    'ATTACK_POTION','SKILL_POTION','POWER_POTION','COLORLESS_POTION','FLEX_POTION','SPEED_POTION',
    'BLESSING_OF_THE_FORGE','REGEN_POTION','ANCIENT_POTION','LIQUID_BRONZE','GAMBLERS_BREW','ESSENCE_OF_STEEL',
    'DUPLICATION_POTION','DISTILLED_CHAOS','LIQUID_MEMORIES','CULTIST_POTION','FRUIT_JUICE','SNECKO_OIL',
    'FAIRY_POTION','SMOKE_BOMB','ENTROPIC_BREW'))


def require(condition,reason):
    if not condition:
        raise InterfaceMismatch(reason)


def version(frame):
    old=frame.state.state_version
    require(old.endswith(FEE_SUFFIX),'Expected the reviewed A193 public-hand-fee contract')
    new=old.removesuffix(FEE_SUFFIX)+FEATURE+FEE_SUFFIX
    return replace(frame,state=replace(frame.state,state_version=new))


def eligible_origin(before,action):
    index=choice_slot(action)
    if before.page!='NEOW_OFFERS' or index is None or index>=4:
        return False
    values=before.state.vector
    start=322+6*index
    return (values[start:start+6]==(9,7,2,3,0,1) and values[:10]==(59,66,99,0,1,20,1,0,10,6)
            and values[16:22]==(2,0,0,0,0,0) and values[22:24]==(13,1))


def options(raw,pouch):
    values=raw.raw_base
    rows=raw.choice_metadata['choices']
    require(values[6:10]==(2,0,10,0) and values[16:19]==(2,*pouch) and not any(values[19:22]),
            'Reward page, starting room or potion inventory differs')
    require(2<=len(rows)<=4,'Invalid Neow potion offer count')
    result=[]
    can_take=0 in pouch
    for i,entry in enumerate(rows):
        last=i==len(rows)-1
        row=values[322+6*i:328+6*i]
        potion=row[1]
        require(entry['slot']==i and entry['sim_action']==81+i and
                entry['source_ref']['container']=='displayed_reward_actions' and
                entry['source_ref']['public_slot']==i and entry['described'] and
                entry['legal']==bool(row[5])==bool(raw.backend_mask[81+i]) and
                entry['parameters']==row[1:5], 'Unbound Neow reward slot')
        if last:
            require(row==(6,0,0,0,0,1) and entry['kind_name']=='SKIP','Missing native-equivalent proceed')
        else:
            require(potion in SILENT_POTIONS and row==(3,potion,0,0,0,int(can_take))
                    and entry['kind_name']=='POTION','Unexpected or unbound potion')
            result.append(int(potion))
    require(not any(values[322+6*len(rows):706]) and not any(raw.backend_mask[81+len(rows):]),
            'Unexpected choice beyond the visible potion list')
    return tuple(result)


def invariant(before,now,page):
    # All core resources and permanent state must survive, apart from the tracked slots and current screen.
    require(now[:6]==before[:6] and now[6]==page and now[7:9]==before[7:9] and now[9]==0
            and now[10:17]==before[10:17] and now[19:322]==before[19:322]
            and now[706:1761]==before[706:1761],'Unexpected side effects in Neow potion reward')


class CompactPolicySession:
    """Install directly over an A193 engine. Other feature wrappers can safely enclose this facade."""
    def __init__(self,delegate=None):
        self.delegate=A193() if delegate is None else delegate
        if not all(hasattr(self.delegate,k) for k in ('_legacy','_inner','_source','_sync')):
            raise ValueError('Install over the A193 engine (or its subclass), inside independent screen wrappers')
        self._lock=RLock()
        self._current=self._bound=self._opening=self._raw=None
        self._targets=()

    def _passthrough(self,public):
        self._opening=self._raw=None
        self._targets=()
        self._bound=public
        self._current=version(public)
        return self._current

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            self._current=None
            return self._passthrough(self.delegate.reset(seed,ascension=ascension,final_act=final_act))

    def reset_fixture(self,request):
        with self._lock:
            self._current=None
            return self._passthrough(self.delegate.reset_fixture(request))

    def _render(self,underlying,pouch,expected=None):
        raw=self.delegate._source._current
        require(raw is self.delegate._raw and raw.engine_steps==underlying.engine_steps
                and underlying.page=='REWARD_UNVERIFIED' and not underlying.done,'Unbound reward source')
        actual=options(raw,pouch)
        invariant(self._opening.state.vector,raw.raw_base,2)
        require(len(actual)==3 if expected is None else actual==expected,'Unexpected remaining reward order')
        values=list(self._opening.state.vector)
        values[:322]=raw.raw_base[:322]
        values[322:706]=[0]*384
        for i,identity in enumerate(actual):
            # CM lists the reward even with a full inventory. Executability stays in supported_actions.
            values[322+6*i:328+6*i]=[3,identity,0,0,0,1]
        values[1769]=len(actual)
        values[2683:2748]=[2]+[0]*64
        values[2968:3114]=[1]+[0]*145
        allowed={171}
        if 0 in pouch:
            allowed.update(choice_action(i) for i in range(len(actual)))
        gaps=['native_neow_reward_inventory_controls_unverified']
        if 0 not in pouch:
            gaps.append('full_inventory_reward_click_outcome_unverified')
        self._targets=actual
        self._bound,self._raw=underlying,raw
        self._current=version(replace(underlying,frame_id=str(uuid4()),page=PAGE,
            state=replace(underlying.state,vector=tuple(values)),policy_mask=None,
            supported_actions=tuple(i in allowed for i in range(ACTION_COUNT)),action_gaps=tuple(gaps)))
        return self._current

    def step(self,action_id,*,frame_id,action_version):
        with self._lock,self.delegate._lock:
            before=self._current
            if before is None or type(frame_id) is not str or frame_id!=before.frame_id or self._bound is not self.delegate._current:
                raise StaleFrameError('Expected the current unused Neow/A193 frame')
            if type(action_version) is not str or action_version!=POLICY_VERSION:
                raise InterfaceMismatch('Expected A193 policy version')
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<193 or not before.supported_actions[action_id]:
                raise UnverifiedSemanticsError('Action is outside the supported public subset')
            aid=int(action_id)
            if before.page!=PAGE:
                self._current=None
                source=self.delegate.step(aid,frame_id=self._bound.frame_id,action_version=action_version)
                if source.page=='REWARD_UNVERIFIED' and eligible_origin(before,aid):
                    self._opening=before
                    require(source.engine_steps==before.engine_steps+1,'Neow reward did not advance once')
                    return self._render(source,(0,0))
                return self._passthrough(source)

            raw=self.delegate._source._current
            if self._raw is not raw or raw is not self.delegate._raw or raw.engine_steps!=self.delegate._source._env.steps:
                raise StaleFrameError('Neow reward engine capture changed')
            pouch=raw.raw_base[17:19]
            targets=options(raw,pouch)
            require(targets==self._targets,'Neow reward list changed')
            index=len(targets) if aid==171 else choice_slot(aid)
            engine=81+index
            opened=self._opening
            legacy=self.delegate._legacy
            self._current=None
            # Reuse the established same-engine reward dispatch and rebind every public layer.
            lower=legacy._dispatch_reward(engine)
            current=self.delegate._sync(legacy._cost_projection(legacy._version(lower)),None)
            require(current.engine_steps==before.engine_steps+1,'Neow reward dispatch step count differs')
            if aid==171:
                require(current.page=='DELEGATED' and current.state.vector[17:19]==pouch,'Proceed did not return to the same inventory')
                invariant(opened.state.vector,current.state.vector,5)
                return self._passthrough(current)
            expected_pouch=list(pouch)
            expected_pouch[expected_pouch.index(0)]=targets[index]
            return self._render(current,tuple(expected_pouch),targets[:index]+targets[index+1:])
