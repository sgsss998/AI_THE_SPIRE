"""Preserve the Writhing Mass implant when its normal victory purse is blocked by Ectoplasm."""
from experiments.reward_ui_adapter.adapter import Unsupported
from ...development_rewards.late_gaps import box_ecto
from ..box_rewards import session as implant
from ..blocked_loot import session as pair
room=box_ecto.room

def install(engine):
    owner=engine._inner.delegate;previous=owner._capture
    def capture(source):
        before=owner._prior;f=previous(source)
        if (not before or source.done or f.page!='REWARD_UNVERIFIED' or owner._reward is not None
                or before.engine_steps+1!=source.engine_steps):return f
        v,w=before.state.vector,source.state.vector;env=owner._provider.backend._env;held=dict(room.game.relics(w))
        if (v[4:10]!=(3,20,9,1,5,0) or w[6:10]!=(2,0,5,0) or v[3:6]!=w[3:6] or not w[0] or v[993]!=implant.MASS
                or any(v[1045:1253]) or implant.SPECIAL.intersection(held) or room.ECTO not in held
                or list(dict(room.game.relics(v)))!=list(held) or w[22]!=v[22]+1
                or room.game.deck(w)!=room.game.deck(v)+((implant.PARASITE,0),)
                or not implant.implant().read(env,source.engine_steps,int(w[3])) or not room.enemy_receipt(env,source.engine_steps)):return f
        try:
            if room.SOZU in held:owner._reward=pair.Dual(owner._provider,owner._delegate)
            else:owner._reward=box_ecto.Blocked(owner._provider,owner._delegate,groups=1,purses=1)
        except Unsupported:return f
        return previous(source)
    owner._capture=capture;return engine
