"""Keep the original Bottled Lightning target and the exact potion discard available together."""
from types import MethodType
from ..elite_claims import lightning
from ..development_rewards.late_gaps import elite_bottle


def adapt(reward):
    publish = reward._publish
    advance = reward.step
    reward.page = lightning.PAGE
    reward.item = lightning.LIGHTNING

    def checked(self):
        backend=self.provider.backend
        if (self.selecting and backend._elite_skills and backend._elite_skills==backend._elite_bottle_slots):
            return elite_bottle.Bottled._publish(self)
        return publish()

    def step(self, action, *, token):
        if self.selecting and self._actions.get(action, ("",))[0]=="drop":
            return elite_bottle.Bottled.step(self,action,token=token)
        return advance(action,token=token)

    reward._publish=MethodType(checked,reward)
    reward.step=MethodType(step,reward)
    reward._r7_potion_discard=True


def install(engine):
    owner=engine._inner.delegate
    original=owner._capture
    def capture(source):
        frame=original(source)
        reward=owner._reward
        if type(reward) is lightning.Bottle and not reward.selecting and not getattr(reward,"_r7_potion_discard",False):
            adapt(reward)
        return frame
    owner._capture=capture
    return engine
