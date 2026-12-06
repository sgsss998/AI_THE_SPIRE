"""Carry the physically observed thieves' purses across an already settled Pandora swap."""
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...deep_state.box_rewards import session as box
from ...later_combat_rewards import session as room

owed=_local_dependencies(room.money.earned,held=box.eligible)

def install(engine):
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        prior=owner._prior;witness=getattr(owner,'_last_fight_purses',None)
        f=old(source)
        if (not prior or owner._reward is not None or f.page!='REWARD_UNVERIFIED' or not box.ended(prior,source)
            or box.BOX not in dict(room.game.relics(source.state.vector))):return f
        env=owner._provider.backend._env;n=owed(prior,source,witness,env)
        if not n:return f
        try:
            reward=room.Recovered(owner._provider,owner._delegate,n)
            room.check_all(owner._provider,reward.rows,True)
        except Unsupported:return f
        owner._reward=reward
        return old(source)
    owner._capture=capture
    return engine
project=room.project
