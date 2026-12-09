"""Recognize the verified event rewards alongside spent Neow's Lament and Incense Burner."""
from dataclasses import replace
from ...mushroom_statue_loot import session as base
from ...incense_elite_reward import session as incense
from ....ordinary_pairs.reward_inventory.session import GAPS

HELD={base.RING,base.game.relic_id('NEOWS_LAMENT'),incense.BURNER}
BRONZE=next(k for k,v in base.POT.items() if v=='LIQUID_BRONZE')
class Mushrooms(base.StatueMushrooms):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();v=self.p.base
        base.require(set(dict(base.game.relics(v)))==HELD and not any(v[17:22]),'Unobserved belt or relics')
        self.rows=self._read()
        base.require([r[0] for r in self.rows]==[4,1,1,1,2,3,6] and 20<=self.rows[0][1]<=30 and
                     self.rows[4][1]==base.MUSHROOM and self.rows[5][1]==BRONZE,'Unobserved earned mushroom layout')
        base.legacy.check_all(provider,self.rows,False)
        virtual=provider.backend._env.clone();before=list(v[:112])
        base.require(virtual.is_valid(85) and virtual.step(85),'Mushroom is not selectable')
        after=tuple(virtual.observe());cell=32+2*int(v[23])
        before[23]+=1;before[cell:cell+2]=[base.MUSHROOM,0]
        base.require(after[:112]==tuple(before) and base.game.deck(v)==base.game.deck(after),'Mushroom changed unrelated resources')
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()

def install(engine):
    # The independent white-beast adapter may also be installed. Install under a
    # separate instance key so its signature and applicability remain independent.
    if getattr(engine,'_memory_mushrooms_attached',False):return engine
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        prior=owner._prior;f=old(source)
        if f.page!='REWARD_UNVERIFIED' or not prior or owner._reward is not None or source.done or prior.engine_steps+1!=source.engine_steps:return f
        v,w=prior.state.vector,source.state.vector
        if (v[4:10]!=(1,20,9,1,3,0) or w[4:10]!=(1,20,2,0,3,0) or v[3]!=w[3] or
                w[0]<=0 or base.game.deck(v)!=base.game.deck(w) or set(dict(base.game.relics(v)))!=HELD or base.game.relics(v)!=base.game.relics(w)):return f
        actors=base.enemy_receipt(owner._provider.backend._env,source.engine_steps)
        if len(actors)!=3 or any(m['id']!='FUNGI_BEAST' or m['hp'] or m['targetable'] or m['escaping'] for m in actors):return f
        try:unit=Mushrooms(owner._provider,owner._delegate)
        except base.Unsupported:return f
        owner._reward=unit
        return old(source)
    owner._capture=capture;engine._memory_mushrooms_attached=True
    return engine

def project(f,engine):
    owner=engine._inner.delegate._reward
    if not isinstance(owner,Mushrooms) or not owner.active or f.page not in ('COMBAT_REWARD','CARD_REWARD') or set(f.action_gaps)-GAPS:return f
    if (owner.p.step_count!=f.engine_steps or owner.provider.peek()!=owner.p or owner.frame().policy.unknown_actions
            or owner._read()!=owner.rows):return f
    buttons={i for i,on in enumerate(f.supported_actions) if on};v=owner.p.base
    if (buttons!=set(owner._actions) or set(v[17:17+int(v[16])])-{0,BRONZE} or any(70<=a<105 for a in buttons)
            or {105+i for i,n in enumerate(v[17:17+int(v[16])]) if n}!={a for a in buttons if 105<=a<110}):return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
