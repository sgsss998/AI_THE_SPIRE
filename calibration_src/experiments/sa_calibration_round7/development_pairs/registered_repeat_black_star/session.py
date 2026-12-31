"""Settle Black Star's next two independent elite relics with previously acquired equipment."""
from experiments.reward_ui_adapter.adapter import Unsupported, require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import session as first

rid = first.game.relic_id
EQUIPMENT = tuple(frozenset(rid(name) for name in ('BLACK_STAR', *pair)) for pair in (
    ('MATRYOSHKA','TINY_CHEST'), ('ANCIENT_TEA_SET','FROZEN_EGG'), ('THE_BOOT','THE_COURIER')))
KNOWN = frozenset.union(*EQUIPMENT)

class RepeatStars(first.Stars):
    initialize = bind(first.Stars.__init__, SUPPORTED=KNOWN)

    def __init__(self,provider,core):
        current=provider.peek()
        require(frozenset(dict(first.game.relics(current.base))) in EQUIPMENT, 'Unknown second-elite equipment')
        self.initialize(provider,core)

def install(engine):
    if getattr(engine,'_registered_repeat_star',False):return engine
    engine._registered_repeat_star=True
    owner=engine._inner.delegate
    parent=owner._capture
    def capture(source):
        before=owner._prior
        frame=parent(source)
        if not before or frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done:return frame
        v,w=before.state.vector,source.state.vector
        if (source.engine_steps!=before.engine_steps+1 or v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0)
                or w[0]<=0 or v[3:6]!=w[3:6] or first.game.deck(v)!=first.game.deck(w)
                or first.game.relics(v)!=first.game.relics(w) or frozenset(dict(first.game.relics(v))) not in EQUIPMENT):
            return frame
        actors=first.combat.enemy_receipt(engine._source._env,source.engine_steps)
        if not actors or any(r['hp'] or r['escaping'] for r in actors):return frame
        try: reward=RepeatStars(owner._provider,owner._delegate)
        except Unsupported:return frame
        owner._reward=reward
        return parent(source)
    owner._capture=capture
    return engine

project=bind(first.project, Stars=RepeatStars)
