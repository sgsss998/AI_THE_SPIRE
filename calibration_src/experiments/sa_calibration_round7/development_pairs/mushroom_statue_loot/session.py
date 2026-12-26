"""Bind the First Act mushroom event with a guaranteed potion from White Beast Statue."""
from experiments.reward_ui_adapter.adapter import Unsupported, require
from ...development_rewards.extra.session import Mushroom, MUSHROOM
from ...development_rewards.encounters.session import enemy_receipt
from ...elite_claims import session as elites
from ...event_results import session as game
from ...later_combat_rewards import session as legacy
from ...shop_range.audit import POT

STATUE = game.relic_id('WHITE_BEAST_STATUE')
RING = game.relic_id('RING_OF_THE_SNAKE')
CARRIED = {RING,STATUE}
FAIRY = next(w for w,n in POT.items() if n=='FAIRY_POTION')
DEXTERITY = next(w for w,n in POT.items() if n=='DEXTERITY_POTION')

class StatueMushrooms(Mushroom):
    def __init__(self,provider,core):
        self.provider,self.core,self.p = provider,core,provider.peek()
        self.rows = self._read()
        v = self.p.base
        require(set(dict(game.relics(v)))==CARRIED and list(v[17:17+int(v[16])])==[FAIRY,0],
                'Unverified carried relics or potion slots at the mushroom fight')
        gold=[r[1] for r in self.rows if r[0]==4]
        require([int(row[0]) for row in self.rows]==[4,1,1,1,2,3,6] and 20<=gold[0]<=30 and
                [r[1] for r in self.rows if r[0]==2]==[MUSHROOM] and
                [r[1] for r in self.rows if r[0]==3]==[DEXTERITY], 'Unverified mushroom event rewards')
        legacy.check_all(provider,self.rows,False)
        j=next(i for i,row in enumerate(self.rows) if row[0]==2)
        trial=provider.backend._env.clone()
        require(trial.is_valid(81+j) and trial.step(81+j), 'Cannot acquire the displayed Odd Mushroom')
        out=tuple(trial.observe())
        expected=list(v[:112]);index=32+2*int(v[23])
        expected[23]+=1;expected[index:index+2]=[MUSHROOM,0]
        require(out[:112]==tuple(expected) and game.deck(v)==game.deck(out), 'Odd Mushroom changed another asset')
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()

def install(engine):
    if getattr(engine,'_statue_mushrooms_attached',False):return engine
    owner=engine._inner.delegate
    previous=owner._capture
    def capture(source):
        prior=owner._prior
        f=previous(source)
        if f.page!='REWARD_UNVERIFIED' or not prior or owner._reward is not None or source.done or prior.engine_steps+1!=source.engine_steps:return f
        v,w=prior.state.vector,source.state.vector
        if (v[4:10]!=(1,20,9,1,3,0) or w[4:10]!=(1,20,2,0,3,0) or v[3]!=w[3] or w[0]<=0
                or game.deck(v)!=game.deck(w) or set(dict(game.relics(v)))!=CARRIED
                or game.relics(v)!=game.relics(w)):return f
        actors=enemy_receipt(owner._provider.backend._env,source.engine_steps)
        if len(actors)!=3 or any(a['id']!='FUNGI_BEAST' or a['hp'] or a['targetable'] or a['escaping'] for a in actors):return f
        try:owner._reward=StatueMushrooms(owner._provider,owner._delegate)
        except Unsupported:return f
        return previous(source)
    owner._capture=capture
    engine._statue_mushrooms_attached=True
    return engine

def project(f,engine):
    if isinstance(engine._inner.delegate._reward,StatueMushrooms):
        return elites.project(f,engine)
    return f
