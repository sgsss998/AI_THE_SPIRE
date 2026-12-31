"""Bind the actual relic dug up at a campfire and preserve the option to leave it there."""
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Frame,RewardView,Exit,require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...event_results import session as game
from ..registered_elite_generation import session as star

FEATHER=game.relic_id("ETERNAL_FEATHER")
HELD={game.relic_id("COFFEE_DRIPPER"),game.relic_id("SHOVEL")}

def shelf(provider,p):
    raw=provider.backend._current;v=p.base
    require(raw.raw_base==v and raw.engine_steps==p.step_count and raw.packet_sha256==raw.choice_metadata["packet_sha256"]
            and v[5:10]==(20,2,0,2,0) and not p.event,"Wrong post-dig shelf")
    rows=[]
    for i,q in enumerate(raw.choice_metadata["choices"]):
        j=322+6*i;r=v[j:j+6];ref=q["source_ref"]
        require(q["described"] and q["slot"]==i==ref["public_slot"] and ref["container"]=="displayed_reward_actions"
                and ref["base_offset"]==j and q["sim_action"]==81+i and q["kind"]==r[0] and q["parameters"]==r[1:5]
                and q["kind_name"]=={2:"RELIC",6:"SKIP"}.get(r[0]) and q["legal"]==p.mask146[81+i]==r[5]==1,
                "Unbound shovel option")
        rows.append(tuple(r))
    allowed=[(2,FEATHER,0,0,0,1),(6,0,0,0,0,1)]
    require(rows in (allowed,allowed[1:]) and not any(v[322+6*len(rows):706]) and not any(p.mask146[81+len(rows):]),
            "Other reward or omitted option")
    return rows

def settled(v,w,take):
    wanted=list(v[:112])
    if take:
        at=32+2*int(v[23]);wanted[23]+=1;wanted[at:at+2]=[FEATHER,0]
    else:wanted[6]=5
    return w[:112]==tuple(wanted) and game.deck(w)==game.deck(v)

class Dig:
    def __init__(self,provider):
        self.provider=provider;self.p=provider.peek();self.rows=shelf(provider,self.p);self.active=True
        require(len(self.rows)==2 and set(dict(game.relics(self.p.base)))==HELD and self.p.base[23]==2 and not any(self.p.base[17:22]),
                "Unverified campfire, existing belt or relic")
        self.publish()
    def publish(self):
        v=list(self.p.base);v[322:706]=[0]*384;self._actions={};env=self.provider.backend._env
        for j,row in enumerate(self.rows):
            take=row[0]==2;aid=110 if take else 171
            trial=env.clone();require(trial.is_valid(81+j) and trial.step(81+j) and trial.steps==self.p.step_count+1
                                     and settled(self.p.base,tuple(trial.observe()),take),"Dig changed unrelated assets")
            if take:v[322:328]=row
            self._actions[aid]=(take,81+j)
        self.token=uuid4().hex;mask=tuple(i in self._actions for i in range(189))
        self.view=Frame(self.token,RewardView(tuple(v),mask,"COMBAT_REWARD",()))
    def frame(self):
        require(self.active,"Consumed shovel reward");return self.view
    def step(self,a,*,token):
        require(self.active and self.token==token and self.p==self.provider.peek() and a in self._actions,"Expired shovel action")
        take,wire=self._actions[a];old=self.p;self.active=False;self.p=self.provider.step(wire)
        require(self.p.step_count==old.step_count+1 and settled(old.base,self.p.base,take),"Unexpected committed shovel outcome")
        if not take:return Exit()
        self.rows=shelf(self.provider,self.p);require(self.rows==[(6,0,0,0,0,1)],"Dig reward remained on the shelf")
        self.active=True;self.publish();return self.view

def install(engine):
    if getattr(engine,"_registered_shovel_dig",False):return engine
    engine._registered_shovel_dig=True;owner=engine._inner.delegate;previous=owner._capture;advance=engine.step;pending=None
    def step(a,*,frame_id,action_version):
        nonlocal pending
        frame=engine._current;raw=engine._source._current
        if frame and raw and frame.frame_id==frame_id and raw.engine_steps==frame.engine_steps and frame.state.vector[5:10]==(20,7,0,2,0):
            links=[b for b in raw.bindings if b.policy_id==a and b.operation=="choose_rest_option" and b.simulator_id==86]
            if len(links)==1 and raw.backend_mask[86]:pending=frame
        try:return advance(a,frame_id=frame_id,action_version=action_version)
        finally:pending=None
    def capture(source):
        f=previous(source)
        if not pending or source.done or owner._reward is not None or f.page!="REWARD_UNVERIFIED" or pending.engine_steps+1!=source.engine_steps:return f
        v,w=pending.state.vector,source.state.vector
        if (v[:6]!=w[:6] or v[10:112]!=w[10:112] or w[5:10]!=(20,2,0,2,0) or game.deck(v)!=game.deck(w)
                or set(dict(game.relics(v)))!=HELD):return f
        try:owner._reward=Dig(owner._provider)
        except Unsupported:return f
        return previous(source)
    owner._capture=capture;engine.step=step;return engine
project=bind(star.project,Stars=Dig)
