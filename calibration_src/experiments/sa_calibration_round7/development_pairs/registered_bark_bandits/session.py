"""Expose the physical mask from the three real bandits with Sacred Bark, an empty belt and no potion drop."""
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bandit_mask_loot import session as old
from ..registered_elite_generation import session as star
held=frozenset(old.GAME.relic_id(n) for n in ('SACRED_BARK','CENTENNIAL_PUZZLE','BAG_OF_PREPARATION','COFFEE_DRIPPER'))
class Mask(old.Reward):
    __init__=bind(old.existing.MaskReward.__init__,CARRIED=held)
    def preflight(self):
        require(frozenset(dict(old.GAME.relics(self.p.base)))==held and self.p.base[23]==4
                and not any(r[0]==3 for r in self.rows), 'Unverified Sacred Bark potion or other equipment')
        super().preflight()
def install(engine):
    if getattr(engine,'_registered_bandit_empty_bark',False):return engine
    engine._registered_bandit_empty_bark=True;owner=engine._inner.delegate;parent=owner._capture
    def capture(source):
        origin=owner._prior;frame=parent(source)
        if not origin or frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done:return frame
        v,w=origin.state.vector,source.state.vector
        if (origin.engine_steps+1!=source.engine_steps or v[5:10]!=(20,9,1,3,0) or w[5:10]!=(20,2,0,3,0)
            or v[:6]!=w[:6] or w[0]<=0 or w[4]!=2 or old.GAME.deck(v)!=old.GAME.deck(w) or old.GAME.relics(v)!=old.GAME.relics(w)
            or frozenset(dict(old.GAME.relics(v)))!=held):return frame
        actors=old.existing.rewards.enemy_receipt(engine._source._env,source.engine_steps)
        if [(r['id'],r['hp'],bool(r['escaping'])) for r in actors]!=[('POINTY',0,False),('ROMEO',0,False),('BEAR',0,False)]:return frame
        try:masked=Mask(owner._provider,owner._delegate)
        except Unsupported:return frame
        owner._reward=masked;return parent(source)
    owner._capture=capture;return engine
def project(frame,engine):
    return old.existing.project(frame,engine) if isinstance(engine._inner.delegate._reward,Mask) else frame
