"""Publish a one-card boss reward with Singing Bowl and an original-verified combat-only bottle after ordinary rewards."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...boss_victory.session import BossReward
from ...development_rewards.encounters import session as room
from ...ordinary_pairs.reward_inventory.session import GAPS
from ..fixed_bowl import session as ordinary
from ..registered_looter_bowl.session import BOWL,CROWN,GAME
from ...advanced_choices.rewards import vouchers
from ...special_loot.session import rows_for
from ...shop_range.audit import POT

BREW=next(k for k,v in POT.items() if v=='GAMBLERS_BREW')
BOMB=next(k for k,v in POT.items() if v=='EXPLOSIVE_POTION')
check_bomb=bind(ordinary.check,BELT={BOMB})
def assets(v):
    return v[3:6]==(16,1,20) and set(dict(GAME.relics(v)))=={BOWL,CROWN} and v[16]==2 and all(n in (0,BREW) for n in v[17:19])
class Guardian(BossReward):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.rows=self._read()
        require([r[0] for r in self.rows]==[4,1,6,14] and self.rows[0][1] in {int((100+n)*.75+.5) for n in range(-5,6)},
                'Expected a single A20 boss purse, rare card and Bowl')
        names=provider.backend._backend.CARD_IDS;rare=set(room.load_pools()[0]['rare'])
        require(names[int(self.rows[1][1])-1] in rare,'Expected an actual rare card')
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()
    def _read(self):
        require(assets(self.p.base),'Changed boss encounter inventory')
        return rows_for(self.p,self.provider,rooms=(7,))
def install(e):
    if getattr(e,'_r7_bowl_guardian',False):return e
    owner=e._inner.delegate;old=owner._capture
    def capture(source):
        prev=owner._prior;f=old(source)
        if not prev or f.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done:return f
        v,w=prev.state.vector,source.state.vector
        if (not assets(v) or not assets(w) or v[6:9]!=(9,1,7) or w[6:10]!=(2,0,7,0)
                or prev.engine_steps+1!=source.engine_steps or GAME.deck(v)!=GAME.deck(w)):return f
        actors=room.enemy_receipt(e._source._env,source.engine_steps)
        if len(actors)!=1 or actors[0]['id']!='THE_GUARDIAN' or actors[0]['hp']!=0:return f
        try:receipt=Guardian(owner._provider,owner._delegate)
        except Unsupported:return f
        owner._reward=receipt
        return old(source)
    owner._capture=capture;e._r7_bowl_guardian=True
    return e
def project(f,e):
    owner=e._inner.delegate._reward
    if type(owner) is ordinary.OrdinaryBowl:
        try:valid=check_bomb(f,owner)
        except Unsupported:return f
        return replace(f,policy_mask=f.supported_actions,action_gaps=()) if valid else f
    if type(owner) is not Guardian or not f.action_gaps or set(f.action_gaps)-GAPS or f.page not in ('COMBAT_REWARD','CARD_REWARD'):return f
    if owner.frame().policy.unknown_actions or not assets(owner.p.base):return f
    v=f.state.vector
    shown=[v[k:k+6] for k in range(322,706,6) if v[k] and not v[k+4]]
    rights={110+j for j in range(len(shown))}|{177 if f.page=='CARD_REWARD' else 171}|{105+j for j,p in enumerate(v[17:19]) if p}
    if vouchers(f,owner)!=shown or set(owner._actions)!=rights or {i for i,z in enumerate(f.supported_actions) if z}!=rights:return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
