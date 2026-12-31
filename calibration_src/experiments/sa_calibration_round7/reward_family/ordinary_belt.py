"""Keep physical potion slots usable while an ordinary gold/card/potion reward is open."""
from dataclasses import replace
from uuid import uuid4
from experiments.reward_discard193.session import DiscardReward
from experiments.reward_ui_adapter.adapter import read_rows, require
from silent_env.runtime import StaleFrameError
from ..combat_rewards.potion_click import PotionRewardControls
from ..shop_range import session as bottles
from ..shop_range.followup import effects


def unchanged_rewards(before, after, slot):
    changed = {0, 1, 17+slot}
    changed.update(range(17, 22))
    for j in range(322, 706, 6):
        if before[j] == 3:
            changed.add(j+5)
    return len(before) == len(after) and all(a == b for i, (a,b) in enumerate(zip(before,after)) if i not in changed)


class OrdinaryBelt:
    frame = PotionRewardControls.frame
    _actions = PotionRewardControls._actions

    def __init__(self, reward, provider):
        self.reward, self.provider, self.core = reward, provider, reward.core
        self.epoch = uuid4().hex

    def _supplement(self, view):
        extra = PotionRewardControls._supplement(self, view)
        raw = self.core._session._current
        v = raw.raw_base
        actual = {(b.policy_id,b.simulator_id) for b in self.core._current.action_bindings}
        for slot, potion in enumerate(v[17:17+int(v[16])]):
            aid, eid = 70+slot, 50+5*slot
            if potion not in bottles.OUTSIDE or (aid,eid) not in actual or not raw.backend_mask[eid]:
                continue
            env = self.core._session._env
            trial = env.clone()
            initial = effects.reader().streams(env)[0] if potion == effects.BREW else None
            if not trial.is_valid(eid) or not trial.step(eid):
                continue
            after = tuple(trial.observe())
            if self._drink(v, after, slot, initial, trial) and unchanged_rewards(v, after, slot):
                extra[aid] = ("drink", eid)
        return extra

    @staticmethod
    def _drink(before, after, slot, initial, env):
        if set(dict(bottles.relics(before))) & bottles.HEAL_MODS:
            return False
        if before[17+slot] == effects.BREW:
            return effects.check_brew(before, after, slot, initial, effects.reader().streams(env)[0])
        return bottles.drank(before, after, slot)

    def step(self, aid, *, token):
        ui = self.reward.reward
        with ui._lock, self.core._lock:
            prior = self.reward.frame()
            if token != (self.epoch, prior.token) or not ui._active:
                raise StaleFrameError("Expired ordinary reward decision")
            extra = self._supplement(prior.policy)
            if aid not in extra:
                return self.reward.step(aid, token=prior.token)
            kind, eid = extra[aid]
            self.epoch = uuid4().hex
            before = self.provider.peek()
            require(ui._provider.peek() == ui._packet, "The reward has changed")
            if kind == "full":
                return self.frame()
            ui._active = False
            try:
                if kind == "dismiss":
                    after = self.provider.step(eid)
                    old_rows = [before.base[i:i+5] for i in range(322,706,6) if before.base[i]]
                    old_rows.pop(eid-81)
                    new_rows = [after.base[i:i+5] for i in range(322,706,6) if after.base[i]]
                    require(before.base[:322] == after.base[:322] and before.base[706:] == after.base[706:]
                            and old_rows == new_rows, "Wrong Sozu reward removed")
                else:
                    env = self.core._session._env
                    slot = aid-(70 if kind == "drink" else 105)
                    initial = effects.reader().streams(env)[0] if kind == "drink" and before.base[17+slot] == effects.BREW else None
                    src = self.core._current
                    self.core.step(aid, frame_id=src.frame_id, action_version=src.action_version)
                    after = self.provider.peek()
                    a,b = before.base, after.base
                    require(unchanged_rewards(a,b,slot), "Reward changed while using a potion slot")
                    if kind == "drink":
                        require(self._drink(a,b,slot,initial,env), "Potion consumption changed unexpected resources")
                    else:
                        belt = list(a[17:22])
                        belt[slot] = 0
                        require(kind == "free" and b[:2] == a[:2] and tuple(belt) == b[17:22], "Wrong potion discarded")
                require(after.step_count == before.step_count+1 and before.relic_ids == after.relic_ids, "Reward advanced unexpectedly")
                ui._epoch += 1
                ui._packet = ui._provider.peek()
                ui._publish()
                ui._active = True
            except Exception:
                ui._active = False
                raise
            return self.frame()


class OrdinaryBeltMixin:
    def _capture(self, source):
        frame = super()._capture(source)
        if type(self._reward) is DiscardReward and frame.page in ("COMBAT_REWARD", "CARD_REWARD"):
            self._reward = OrdinaryBelt(self._reward, self._provider)
            return super()._capture(source)
        return frame


def project(frame, engine):
    owner = engine._inner.delegate._reward
    if not isinstance(owner, OrdinaryBelt) or frame.page not in ("COMBAT_REWARD","CARD_REWARD"):
        return frame
    if set(frame.action_gaps) - {"native_reward_legal_oracle_partial","inventory_or_claim_actions_unverified",
                                  "real_reward_inventory_actions_lack_verified_transitions"}:
        return frame
    ui = owner.reward.reward
    physical = read_rows(ui._packet)
    raw = owner.provider.peek()
    v = frame.state.vector
    if raw.step_count != frame.engine_steps or raw.base[16:22] != v[16:22]:
        return frame
    if frame.page == "CARD_REWARD":
        rows = [r[:4] for _,r in physical[1]]
        rights = {177}
    else:
        rows = [r[:4] for k in (4,3) for _,r in physical[k]]
        if physical[1]:
            rows.append((15,0,0,0))
        rights = {171}
    if rows != [v[i:i+4] for i in range(322,706,6) if v[i] and not v[i+4]]:
        return frame
    rights.update(110+i for i in range(len(rows)))
    for j, potion in enumerate(v[17:17+int(v[16])]):
        if potion:
            rights.add(105+j)
            if potion in bottles.OUTSIDE:
                rights.add(70+j)
    if rights != {a for a, available in enumerate(frame.supported_actions) if available}:
        return frame
    return replace(frame, policy_mask=frame.supported_actions, action_gaps=())
