"""A resolved Pandora swap coexists with Ectoplasm's exact zero-gold receipt."""
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...special_loot import session as cards
from ..encounters import session as room
from ...deep_state.box_rewards import session as box
from ...advanced_choices import rewards as menus
from ..session import BlockedAmounts

def allowed(v):
    held=room.game.relics(v);ids=set(dict(held))
    return (0<len(ids)==len(held)<40 and {room.ECTO,box.BOX}<=ids<=room.prev.KNOWN|{room.ECTO,box.BOX,room.DARK,room.ABACUS}
            and not ids&(room.prev.SCOPE_EXCEPTIONS-{room.ECTO,cards.WHEEL}))
owed=_local_dependencies(room.prev.money.earned,held=allowed)
class Blocked(room.Room):
    __init__=_local_dependencies(room.Room.__init__,held=allowed)
class Stolen(room.BigPurse):
    def __init__(self,provider,core,n):
        rs=room.physical(provider,provider.peek())
        require(rs[0][:2]==(4,n) and rs[1][0]==4,'Wrong blocked stolen purse')
        self.amounts=BlockedAmounts(provider,n,rs[1][1])
        groups=2 if cards.WHEEL in dict(room.game.relics(provider.peek().base)) else 1
        Blocked.__init__(self,provider,core,groups=groups,purses=2)

def install(engine):
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        before=owner._prior;watch=getattr(owner,'_last_fight_purses',None)
        f=old(source);w=source.state.vector
        if (not before or before.engine_steps+1!=source.engine_steps or not w[0] or not allowed(w) or f.page!='REWARD_UNVERIFIED'
                or owner._reward is not None or w[6:10]!=(2,0,5,0)):return f
        v=before.state.vector
        if (v[3:6]!=w[3:6] or v[6:10]!=(9,1,5,0) or room.game.deck(v)!=room.game.deck(w)
                or list(dict(room.game.relics(v)))!=list(dict(room.game.relics(w)))):return f
        env=owner._provider.backend._env;actors=room.enemy_receipt(env,source.engine_steps)
        if not actors:return f
        n=owed(before,source,watch,env)
        if n is None and any(a['id'] in ('LOOTER','MUGGER') for a in actors):return f
        try:
            groups=2 if cards.WHEEL in dict(room.game.relics(w)) else 1
            reward=Stolen(owner._provider,owner._delegate,n) if n else Blocked(owner._provider,owner._delegate,groups=groups,purses=int(not all(a['escaping'] for a in actors)))
        except Unsupported:return f
        owner._reward=reward;return old(source)
    owner._capture=capture;return engine
project=_local_dependencies(menus.project,SOURCES=menus.SOURCES+(Blocked,Stolen))
