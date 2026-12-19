"""Execute a verified discard through the owning environment, retaining its reward-page state."""
from dataclasses import replace
from experiments.ordinary_reward_inventory193.session import InventorySetup
from experiments.reward_mask_parity193.session import allowed_inventory, POTION_IDS
from experiments.reward_ui_adapter.adapter import RewardSession, require
from experiments.shop_progress193 import ShopEngine
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError

class DiscardReward:
    def __init__(self, reward, core):
        self.reward = reward
        self.core = core

    def _bindings(self):
        view=self.reward.frame().policy
        v=view.base1761
        if (v[3]<=0 or v[4:6]!=(1,20) or v[6] not in (2,10) or v[7:10]!=(0,5,0)
                or v[16]!=2 or any(v[19:22]) or not allowed_inventory(v)
                or not 0<v[22]<96 or any(p and p not in POTION_IDS for p in v[17:19])):
            return {}
        # With two full slots and an unclaimed potion, discarding can also enable a reward row.
        # That is a different receipt than a one-slot-only change.
        packet=self.reward._packet
        if all(v[17:19]) and any(packet.base[i]==3 for i in range(322,706,6)):
            return {}
        source=self.core._current
        if source is None:
            return {}
        actual={(b.policy_id,b.simulator_id) for b in source.action_bindings}
        return {105+j:('discard',75+j) for j,value in enumerate(v[17:19])
                if value and packet.base[17+j]==value and packet.mask146[75+j] and (105+j,75+j) in actual}

    @property
    def _actions(self):
        return self.reward._actions | self._bindings()

    def frame(self):
        prior=self.reward.frame()
        new=self._bindings()
        return replace(prior,policy=replace(prior.policy,
            mask189=tuple(int(x or i in new) for i,x in enumerate(prior.policy.mask189)),
            unknown_actions=tuple(i for i in prior.policy.unknown_actions if i not in new)))

    def step(self,action,*,token):
        if action not in (105,106):
            return self.reward.step(action,token=token)
        ui=self.reward
        with ui._lock,self.core._lock:
            if token!=ui.frame().token or not ui._active:
                raise StaleFrameError('Discard requires the current reward decision')
            before=ui._provider.peek()
            origin=self.core._current
            raw=self.core._session._current
            require(action in self._bindings() and before==ui._packet and raw.frame_id==origin.frame_id
                    and self.core._session._env.is_valid(75+action-105),
                    'Unverified original potion slot or stale backing reward')
            slot=action-105
            public_before=ui.frame().policy
            ui._epoch+=1
            ui._active=False
            self.core.step(action,frame_id=origin.frame_id,action_version=POLICY_VERSION)
            after=ui._provider.peek()
            i=17+slot
            require(after.step_count==before.step_count+1 and after.relic_ids==before.relic_ids
                    and after.event==before.event and before.base[i] in POTION_IDS and after.base[i]==0
                    and before.base[:i]==after.base[:i] and before.base[i+1:]==after.base[i+1:]
                    and after.mask146[75+slot]==0 and before.mask146[81:]==after.mask146[81:],
                    'Engine discard must clear only the paid slot and preserve the reward choices')
            ui._packet=after
            ui._publish()
            ui._active=True
            public_after=ui.frame().policy
            if (public_after.page!=public_before.page or public_after.base1761[:i]!=public_before.base1761[:i]
                    or public_after.base1761[i+1:]!=public_before.base1761[i+1:]):
                ui._active=False
                raise RuntimeError('The visible reward or previously revealed card memory changed')
            return self.frame()

class DiscardSetup(InventorySetup):
    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            self._ordinary_run=(ascension==20 and final_act is True)
            return super().reset(seed,ascension=ascension,final_act=final_act)

    def reset_fixture(self,request):
        with self._lock:
            self._ordinary_run=False
            return super().reset_fixture(request)

    def _capture(self,source):
        f=super()._capture(source)
        previous=self._prior
        ordinary=(self._ordinary_run and previous is not None and previous.engine_steps+1==f.engine_steps
                  and previous.state.vector[4:10]==(1,20,9,1,5,0)
                  and previous.state.vector[3:6]==source.state.vector[3:6])
        if ordinary and f.page=='COMBAT_REWARD' and isinstance(self._reward,RewardSession):
            self._reward=DiscardReward(self._reward,self._delegate)
            buttons=self._reward.frame().policy.mask189
            self._current=replace(f,supported_actions=tuple(map(bool,buttons)))
        return self._current

class DiscardEngine(ShopEngine):
    setup_class=DiscardSetup

def make_session(backing=None):
    from silent_env.silent_a20 import make_session as base
    if backing is not None and not isinstance(backing,DiscardEngine):
        raise TypeError('Expected an environment with source-bound reward discard')
    return base(backing if backing is not None else DiscardEngine())
