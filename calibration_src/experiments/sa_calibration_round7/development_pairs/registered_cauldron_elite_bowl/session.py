"""The sixth card ends an elite fight before the Cauldron owner's Bowl, tail, and potion choices."""
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bowl_elite_loot import session as base

party=base.CRANE | {base.rid('CAULDRON')}
class Bowl(base.EliteBowl):
    __init__=bind(base.EliteBowl.__init__,DROPS={party:base.rid('LIZARD_TAIL')})

def install(engine):
    if getattr(engine,'_registered_cauldron_elite_bowl',False):return engine
    engine._registered_cauldron_elite_bowl=True
    owner=engine._inner.delegate;prior=owner._capture
    def capture(source):
        before=owner._prior;frame=prior(source)
        if not before or frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done:return frame
        v,w=before.state.vector,source.state.vector;held=base.game.relics(v)
        if (v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0) or set(dict(held))!=party
            or dict(held)[base.CHOKER]!=6 or base.game.relics(w)!=tuple((k,0 if k==base.CHOKER else n) for k,n in held)
            or v[:6]!=w[:6] or w[0]<=0 or base.game.deck(v)!=base.game.deck(w) or before.engine_steps+1!=source.engine_steps):return frame
        actors=base.star.combat.enemy_receipt(engine._source._env,source.engine_steps)
        if len(actors)!=1 or actors[0]['id']!='GREMLIN_NOB' or actors[0]['hp'] or actors[0]['escaping']:return frame
        try:reward=Bowl(owner._provider,owner._delegate)
        except Unsupported:return frame
        owner._reward=reward
        return prior(source)
    owner._capture=capture
    return engine
project=bind(base.star.project,Stars=Bowl)
