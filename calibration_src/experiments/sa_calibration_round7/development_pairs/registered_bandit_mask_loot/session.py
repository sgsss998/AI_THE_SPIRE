"""Settle physical Red Mask drops for inventories with neutral gain-gold, card and potion effects."""
import json
from pathlib import Path
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..masked_bandits.loot import session as existing
from ..registered_library_effects import session as library

RULES=json.loads(Path(__file__).with_name('ORIGINAL_HOOKS.json').read_bytes())
NEUTRAL={int(w) for w,r in RULES['relics'].items() if r['hooks']==['AbstractRelic']*6}
GAME=existing.game
# These inventory modifiers are explicitly handled by the existing reward owner or by other families.
SPECIAL={GAME.relic_id(n) for n in ('ECTOPLASM','SOZU','PRISMATIC_SHARD','PRAYER_WHEEL','SINGING_BOWL',
             'BUSTED_CROWN','QUESTION_CARD','WHITE_BEAST_STATUE','GOLDEN_IDOL','BLACK_STAR','SACRED_BARK')}

class Reward(existing.MaskReward):
    __init__=bind(existing.MaskReward.__init__,CARRIED=NEUTRAL-SPECIAL)
    def preflight(self):
        super().preflight()
        before=self.p.base;env=self.provider.backend._env
        require(1<=int(before[16])<=5 and not any(before[17:22]),'Original empty-belt entry required')
        loot=[r for r in self.rows if r[0]==3]
        require(all(int(r[1]) in library.DISCARD_ONLY for r in loot),'Unverified incoming potion permissions')
        j=len(self.rows)-1
        clone=env.clone()
        require(self.rows[j]==(6,0,0,0,0,1) and clone.is_valid(81+j) and clone.step(81+j),'Wrong skip binding')
        after=tuple(clone.observe())
        require(after[6]==5 and after[:6]==before[:6] and after[12:15]==before[12:15] and after[16:24]==before[16:24]
                and after[32:112]==before[32:112] and GAME.deck(after)==GAME.deck(before),'Skipping changed physical assets')

def install(e):
    if getattr(e,'_r7_bandit_mask_effects',False):return e
    owner=e._inner.delegate;previous=owner._capture
    def capture(source):
        before=owner._prior;f=previous(source)
        if not before or source.done or f.page!='REWARD_UNVERIFIED' or owner._reward is not None or before.engine_steps+1!=source.engine_steps:return f
        v,w=before.state.vector,source.state.vector
        if (w[4]!=2 or v[5:10]!=(20,9,1,3,0) or w[5:10]!=(20,2,0,3,0) or v[3:6]!=w[3:6] or w[0]<=0
                or GAME.deck(v)!=GAME.deck(w) or [k for k,_ in GAME.relics(v)]!=[k for k,_ in GAME.relics(w)]):return f
        actors=existing.rewards.enemy_receipt(owner._provider.backend._env,source.engine_steps)
        if list((m['id'],m['hp'],bool(m['escaping'])) for m in actors)!=[('POINTY',0,False),('ROMEO',0,False),('BEAR',0,False)]:return f
        try:receipt=Reward(owner._provider,owner._delegate)
        except Unsupported:return f
        owner._reward=receipt
        return previous(source)
    owner._capture=capture;e._r7_bandit_mask_effects=True
    return e

def project(f,e):
    return existing.project(f,e) if isinstance(e._inner.delegate._reward,Reward) else f
