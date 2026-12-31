"""Bind the original Act 2 event's ordered post-victory purse, mask and card choices."""
from experiments.reward_ui_adapter.adapter import require, Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ....development_rewards.encounters import session as rewards
from ....elite_claims import session as elites
from ....event_results import session as game

MASK=game.relic_id('RED_MASK')
CARRIED={game.relic_id(name) for name in (
    'RING_OF_THE_SNAKE','PEN_NIB','BLACK_STAR','TINY_HOUSE','REGAL_PILLOW','MERCURY_HOURGLASS','ORICHALCUM',
    'CALIPERS','SOZU','ASTROLABE','ODD_MUSHROOM','HORN_CLEAT','COFFEE_DRIPPER','RUNIC_PYRAMID','SHURIKEN',
    'FUSION_HAMMER','SACRED_BARK','CAPTAINS_WHEEL')}


class MaskReward(rewards.Elite):
    step=_local_dependencies(elites.Elite.step,COUNTERS={MASK:0})

    def __init__(self,provider,core):
        super().__init__(provider,core)
        v=self.p.base
        held=dict(game.relics(v))
        require(set(held)<=CARRIED and MASK not in held,'Unverified modifier of event loot')
        require(sorted(int(r[0]) for r in self.rows) in ([1,1,1,2,4,6],[1,1,1,2,3,4,6]),'Additional reward family')
        gold=[r[1] for r in self.rows if r[0]==4]
        require(25<=gold[0]<=35 and all(r[3]==0 for r in self.rows),'Unbound event gold or card bundle')
        self.preflight()

    def preflight(self):
        v=self.p.base;env=self.provider.backend._env
        for j,row in enumerate(self.rows):
            kind,item,up,group,aux,enabled=row
            if kind==6:continue
            trial=env.clone()
            require(trial.steps==self.p.step_count and bool(trial.is_valid(81+j))==bool(enabled),'Wrong physical reward')
            if not enabled:
                require(kind==3 and all(v[17:17+int(v[16])]),'Only a full belt may disable a physical item')
                continue
            require(trial.step(81+j) and trial.steps==self.p.step_count+1,'Claim failed to advance')
            w=tuple(trial.observe());want=list(v[:112]);deck=game.deck(v)
            if kind==1:
                want[22]+=1;deck+=((int(item),int(up)),)
            elif kind==2:
                require(item==MASK,'Unexpected event relic')
                slot=32+2*int(v[23]);want[23]+=1;want[slot:slot+2]=[MASK,0]
            elif kind==3 and rewards.SOZU not in dict(game.relics(v)):
                slot=next(i for i in range(int(v[16])) if not v[17+i]);want[17+slot]=item
            elif kind==4:want[2]+=item
            require(w[:112]==tuple(want) and game.deck(w)==deck,'Different settlement for the selected event reward')


def install(engine):
    if getattr(engine,'_masked_loot_attached',False):return engine
    owner=engine._inner.delegate;previous=owner._capture
    def capture(source):
        old=owner._prior
        f=previous(source)
        if not old or f.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done or old.engine_steps+1!=source.engine_steps:return f
        v,w=old.state.vector,source.state.vector
        if (v[5:10]!=(20,9,1,3,0) or w[5:10]!=(20,2,0,3,0) or v[3:6]!=w[3:6] or w[4]!=2 or w[0]<=0
                or game.deck(v)!=game.deck(w) or [i for i,_ in game.relics(v)]!=[i for i,_ in game.relics(w)]):return f
        env=owner._provider.backend._env
        actors=rewards.enemy_receipt(env,source.engine_steps)
        if [m['id'] for m in actors]!=['POINTY','ROMEO','BEAR'] or any(m['hp']!=0 or m['escaping'] for m in actors):return f
        try:reward=MaskReward(owner._provider,owner._delegate)
        except Unsupported:return f
        owner._reward=reward
        return previous(source)
    owner._capture=capture
    engine._masked_loot_attached=True
    return engine


def project(f,e):
    if isinstance(e._inner.delegate._reward,MaskReward):return elites.project(f,e)
    return f
