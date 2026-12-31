"""Apply the original Act I/II rare-card boss reward rules after Pandora's Box has resolved."""
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...deep_state.box_rewards import session as box
from ..encounters import session as room
from .wheel_purses import eligible

class Stock(room.Room):
    __init__=_local_dependencies(room.Room.__init__,held=eligible)
class Boss(room.Boss):
    __init__=_local_dependencies(room.Boss.__init__,Room=Stock)

def install(engine):
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        prior=owner._prior;f=old(source)
        if (not prior or f.page!='REWARD_UNVERIFIED' or owner._reward is not None or prior.engine_steps+1!=source.engine_steps
                or source.done):return f
        v,w=prior.state.vector,source.state.vector
        if (v[6:10]!=(9,1,7,0) or w[6:10]!=(2,0,7,0) or w[4] not in (1,2) or not w[0] or v[3:6]!=w[3:6]
                or room.game.deck(v)!=room.game.deck(w) or list(dict(room.game.relics(v)))!=list(dict(room.game.relics(w)))
                or box.BOX not in dict(room.game.relics(w)) or not room.enemy_receipt(owner._provider.backend._env,source.engine_steps)):return f
        try:owner._reward=Boss(owner._provider,owner._delegate)
        except Unsupported:return f
        return old(source)
    owner._capture=capture;return engine

project=_local_dependencies(room.menus.project,SOURCES=room.menus.SOURCES+(Boss,))
