"""Preserve the independent green key and the actual power picker for the same burning elite victory."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Frame, Unsupported, require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...development_rewards.late_gaps import elite_bottle as bottle
from ...event_results import session as game
from ..registered_elite_generation import session as star

PARTY = {game.relic_id("RING_OF_THE_SNAKE"),game.relic_id("BRONZE_SCALES")}
TORNADO = game.relic_id("BOTTLED_TORNADO")

class BurningBottle(bottle.Bottled):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.selecting=False
        self.rows=self._read()
        require([x[0] for x in self.rows]==[4,1,1,1,2,5,3,6] and self.rows[4][1]==TORNADO
                and not any(self.p.base[17:22]),"Wrong burning elite reward or potion belt")
        self.item=TORNADO
        self.page=bottle.PAGES["POWER"]
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()

    def _read(self):
        return star.rows(self.provider,self.p)

    def _publish(self):
        super()._publish()
        keys=[j for j,r in enumerate(self.rows) if r[0]==5]
        if self.selecting or self.bundle is not None or not keys:
            return
        j,=keys
        pos=sum(1 for r in self.rows if r[0] in (4,2))
        aid=110+pos
        trial=self.provider.backend._env.clone()
        start=star.effects.reader().streams(trial)[1]
        require(trial.is_valid(81+j) and trial.step(81+j) and trial.steps==self.p.step_count+1,"Green key unavailable")
        end=star.effects.reader().streams(trial)[1]
        w=tuple(trial.observe())
        remain=[w[x:x+6] for x in range(322,706,6) if w[x]]
        require(self._settled("green",self.rows[j],self.p.base,w,start,end) and star.expected_rows(self.rows,remain,j),
                "Green key clone changed the bottle or other rewards")
        self.choices={k+int(aid<=k<170):val for k,val in self.choices.items()}
        self._actions={k+int(aid<=k<170):val for k,val in self._actions.items()}
        self.choices[aid]=("green",j)
        self._actions[aid]=("green",81+j)
        v=list(self.view.policy.base1761);k=322+6*pos
        v[k+6:706]=v[k:700];v[k:k+6]=self.rows[j]
        mask=tuple(a in self._actions for a in range(189))
        self.view=Frame(self.token,replace(self.view.policy,base1761=tuple(v),mask189=mask))

    _settled=star.Stars._settled

    def step(self,action,*,token):
        if not self.selecting and self.choices.get(action,(None,None))[0]=="green":
            return star.Stars.step(self,action,token=token)
        return super().step(action,token=token)

def install(engine):
    if getattr(engine,"_registered_burning_bottle",False):
        return engine
    engine._registered_burning_bottle=True
    owner=engine._inner.delegate
    previous=owner._capture
    def capture(source):
        before=owner._prior
        frame=previous(source)
        if not before or frame.page!="REWARD_UNVERIFIED" or owner._reward is not None or source.done:
            return frame
        v,w=before.state.vector,source.state.vector
        if (source.engine_steps!=before.engine_steps+1 or v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0)
                or w[0]<=0 or v[3:6]!=w[3:6] or game.relics(w)!=game.relics(v)
                or set(dict(game.relics(v)))!=PARTY or game.deck(v)!=game.deck(w) or w[13]):
            return frame
        actors=star.combat.enemy_receipt(engine._source._env,source.engine_steps)
        if [m["id"] for m in actors]!=["SENTRY"]*3 or any(m["hp"] or m["escaping"] for m in actors):
            return frame
        try:
            owner._reward=BurningBottle(owner._provider,owner._delegate)
        except Unsupported:
            return frame
        return previous(source)
    owner._capture=capture
    return engine

project=bind(star.project,Stars=BurningBottle)
