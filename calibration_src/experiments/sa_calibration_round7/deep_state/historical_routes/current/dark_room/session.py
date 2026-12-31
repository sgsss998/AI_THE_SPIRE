"""Recover the ordinary third-act loot after the last Darkling falls beside two dormant allies."""
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....darkling_loot import session as last
from ..automaton import session as copper
from ..fish import session as ceramic

def two_remaining(before,source,action,engine):
    a,b=before.state.vector,source.state.vector
    if (not isinstance(action,int) or not 10<=action<40 or a[4:10]!=(3,20,9,1,5,0) or b[6:10]!=(2,0,5,0)
            or a[3:6]!=b[3:6] or a[:3]!=b[:3] or a[12:23]!=b[12:23] or any(a[1149:1253])
            or last.room.game.deck(a)!=last.room.game.deck(b) or a[984]<=0):return False
    j,k=divmod(action-10,10)
    card=a[1253+6*k:1259+6*k];native=engine._source._backend.CARD_IDS
    if not card[0] or native[int(card[0])-1]!='Shiv' or any(a[i] for i in (912,942,986,991)):return False
    rows=last.family.r3.ordinary.rows(a)[:3]
    if any(x[0]!=last.ID for x in rows):return False
    survivors=[i for i,x in enumerate(rows) if x[6]]
    if j not in survivors or len(survivors)!=2:return False
    ally=next(i for i in survivors if i!=j);paused=next(i for i in range(3) if i not in survivors)
    damage=4+2*int(card[1]>0)
    if not (rows[paused][5] and rows[paused][1]==0 and 0<rows[j][1]+rows[j][3]<=damage
            and 0<rows[ally][1]+rows[ally][3]<=a[984]):return False
    w=last.family.r3.ordinary.observer().inspect(engine._source._env)
    return (w['steps']==source.engine_steps and not any(w[key] for key in ('in_battle','undecided','alive','queue','card_queue'))
            and w['physical_order']==[0,1,2] and len(w['rows'])==3 and all(
                x['id']=='DARKLING' and not any(x[key] for key in ('targetable','hp','will_escape','escaping')) and
                x['max']==rows[i][2] and x['half_dead']==(i!=ally) for i,x in enumerate(w['rows'])))

def install(engine):
    owner=engine._inner.delegate;old=owner._capture;old_step=engine.step;requested=None
    def advance(a,*,frame_id,action_version):
        nonlocal requested
        requested=a
        try:return old_step(a,frame_id=frame_id,action_version=action_version)
        finally:requested=None
    def capture(source):
        b=owner._prior;out=old(source)
        if (b is None or out.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done
            or b.engine_steps+1!=source.engine_steps):return out
        if not (last.settled(b,source,engine._source._env) or two_remaining(b,source,requested,engine)):return out
        v=source.state.vector
        if not copper.inventory(v) or ceramic.FISH in dict(last.room.game.relics(v)):return out
        try:reward=copper.Stock(owner._provider,owner._delegate)
        except Unsupported:return out
        owner._reward=reward
        return old(source)
    owner._capture=capture;engine.step=advance
    return engine
project=bind(copper.room.menus.project,SOURCES=copper.room.menus.SOURCES+(copper.Stock,))
