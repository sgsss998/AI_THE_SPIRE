"""Bell's three independent gifts, held battle-only potions and War Paint's actual skill upgrades."""
from experiments.reward_ui_adapter.adapter import Exit,Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_boss_relic_offers import session as prior
from ...shop_range.followup import effects
from ...event_results import session as game

def ids(names):
    return tuple(game.relic_id(n) for n in names)

AKABEKO,QUESTION,INCENSE,PAINT,DARK=ids(("AKABEKO","QUESTION_CARD","INCENSE_BURNER","WAR_PAINT","DARKSTONE_PERIAPT"))
COUNTERS={AKABEKO:0,QUESTION:0,INCENSE:1,PAINT:0,DARK:0}
GIFTS={(AKABEKO,QUESTION,INCENSE),(PAINT,DARK,INCENSE)}
PARTIES=(set(ids(("VELVET_CHOKER","PANTOGRAPH","CALLING_BELL"))),set(ids(("RING_OF_THE_SNAKE","QUESTION_CARD","LANTERN","CALLING_BELL"))))
BATTLERS={int(effects.base.POTIONS[k])+1 for k in ("COLORLESS_POTION","FEAR_POTION")}
shelf=bind(prior.old.shelf,PASSIVE=set(COUNTERS))

def misc(env):
    return tuple(effects.reader().streams(env)[1])

def check(v,w,rows,index,start,end):
    kind,item=rows[index][:2]
    if kind==6:
        prior.expected(v,rows,index,w)
        return
    require(kind==2 and item in COUNTERS and item not in dict(game.relics(v)) and v[23]<40,"Bell item already owned or out of range")
    deck,words=effects.paint(v,start) if item==PAINT else (game.deck(v),start)
    expected=list(v[:112]);at=32+2*int(v[23]);expected[23]+=1;expected[at:at+2]=[item,COUNTERS[item]]
    rest=rows[:index]+rows[index+1:]
    actual=tuple(w[j:j+6] for j in range(322,322+6*len(rest),6))
    require(tuple(expected)==w[:112] and deck==game.deck(w) and tuple(words)==end and rest==actual
            and not any(w[322+6*len(rest):706]),"Unrelated Bell gift, card, potion or random stream changed")

class Gifts(prior.Reward):
    initial=bind(prior.old.Bell.__init__,shelf=shelf)
    def __init__(self,provider,source):
        self.warned=self.tip=False
        self.initial(provider,source)
        v=self.packet.base
        require(set(dict(game.relics(v))) in PARTIES and tuple(r[1] for r in self.rows[:-1]) in GIFTS
                and all(x==0 or x in BATTLERS for x in v[17:22]),"Unverified Bell party or belt")
        env=provider.backend._env;words=misc(env)
        for j in range(len(self.rows)):
            trial=env.clone()
            require(trial.is_valid(81+j) and trial.step(81+j),"Inaccessible gift")
            check(v,tuple(trial.observe()),self.rows,j,words,misc(trial))

    def step(self,action,*,token):
        require(self.active and self.token==token and self.provider.peek()==self.packet and action in self._actions,
                "Stale or unavailable Bell choice")
        op,wire=self._actions[action]
        if op in ("confirm","warn","dismiss"):
            return super().step(action,token=token)
        env=self.provider.backend._env
        before=self.packet;v=before.base;words=misc(env)
        if op=="discard":
            core=self.provider.delegate;frame=core._current
            core.step(action,frame_id=frame.frame_id,action_version=frame.action_version)
            result=self.provider.peek();want=list(v[:112]);want[17+action-105]=0
            require(result.step_count==before.step_count+1 and result.base[:112]==tuple(want) and game.deck(v)==game.deck(result.base)
                    and shelf(self.provider,result)==self.rows and words==misc(env),"Discard changed a gift or another player asset")
        else:
            require(op in ("take","leave"),"Unknown Bell operation")
            j=wire-81
            trial=env.clone();require(trial.is_valid(wire) and trial.step(wire),"Missing gift")
            check(v,tuple(trial.observe()),self.rows,j,words,misc(trial))
            result=self.provider.step(wire);self.active=False
            require(result.step_count==before.step_count+1,"Bell operation did not commit once")
            check(v,result.base,self.rows,j,words,misc(env))
            if op=="leave":return Exit()
            rest=shelf(self.provider,result)
            require(rest==self.rows[:j]+self.rows[j+1:],"Wrong remaining Bell gifts")
            self.rows=rest
        self.packet=result;self.active=True;self.publish();return self.frame()

attach=bind(prior.old.install,Bell=Gifts)
def install(engine):
    if getattr(engine,"_registered_belt_bell",False):return engine
    engine._registered_belt_bell=True
    return attach(engine)
project=bind(prior.project,_project=bind(prior.old.project,Bell=Gifts),Reward=Gifts)
