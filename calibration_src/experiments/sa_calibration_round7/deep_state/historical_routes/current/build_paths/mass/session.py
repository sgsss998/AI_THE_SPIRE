"""Expose each verified ordinary reward after the Writhing Mass has already implanted its Parasite."""
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...automaton import session as copper
from .....box_rewards import session as mass
from ...shape_offers.session import battle
room=copper.room

def settled(before,source,w,env):
    a,b=before.state.vector,source.state.vector
    return (not before.done and not source.done and before.engine_steps+1==source.engine_steps
        and a[4:10]==(3,20,9,1,5,0) and b[6:10]==(2,0,5,0) and a[3:6]==b[3:6]
        and 0<b[0]<=b[1]==a[1] and a[2]==b[2] and a[12:17]==b[12:17] and b[22]==a[22]+1 and a[23]==b[23]
        and a[993]==mass.MASS and not any(a[1045:1253]) and room.game.deck(a)+((mass.PARASITE,0),)==room.game.deck(b)
        and [i for i,c in room.game.relics(a)]==[i for i,c in room.game.relics(b)] and copper.inventory(b)
        and not mass.SPECIAL.intersection(dict(room.game.relics(b))) and w['steps']==source.engine_steps
        and not any(w[k] for k in ('in_battle','undecided','alive','queue','card_queue'))
        and w['physical_order']==[0] and len(w['rows'])==1 and w['rows'][0]['id']=='WRITHING_MASS'
        and not any(w['rows'][0][k] for k in ('hp','targetable','half_dead','escaping','will_escape'))
        and mass.implant().read(env,source.engine_steps,int(b[3])))

def install(engine):
    holder=engine._inner.delegate;previous=holder._capture
    def capture(source):
        before=holder._prior;out=previous(source)
        if before is None or out.page!='REWARD_UNVERIFIED' or holder._reward is not None:return out
        if before.state.vector[993]!=mass.MASS or source.state.vector[6:9]!=(2,0,5):return out
        env=engine._source._env
        if not settled(before,source,battle.r3.ordinary.observer().inspect(env),env):return out
        try:reward=copper.Stock(holder._provider,holder._delegate)
        except Unsupported:return out
        holder._reward=reward
        return previous(source)
    holder._capture=capture
    return engine
project=_local_dependencies(room.menus.project,SOURCES=room.menus.SOURCES+(copper.Stock,))
