"""Settle ordinary loot when a lethal poison tick triggers a Darkling corpse explosion."""
from experiments.reward_ui_adapter.adapter import Unsupported
from ..darkling_loot import session as last
from ...development_rewards.late_gaps import wheel_purses as ordinary

def settled(before,source,env):
    a,b=before.state.vector,source.state.vector
    if (a[4:10]!=(3,20,9,1,5,0) or b[6:10]!=(2,0,5,0) or a[3:6]!=b[3:6] or not b[0] or any(a[1149:1253])
            or last.room.game.deck(a)!=last.room.game.deck(b) or list(dict(last.room.game.relics(a)))!=list(dict(last.room.game.relics(b)))):return False
    rows=last.family.r3.ordinary.rows(a)[:3];poison=last.family.STATUS['POISON'];bomb=last.family.STATUS['CORPSE_EXPLOSION']
    if any(r[0]!=last.ID or r[4:7]!=(0,0,1) for r in rows):return False
    victims=[i for i,r in enumerate(rows) if 0<r[1]<=r[poison] and r[bomb]>0]
    if len(victims)!=1:return False
    victim=victims[0];others=[i for i in range(3) if i!=victim];final=others[-1]
    damage=rows[victim][2]*rows[victim][bomb]
    if any(rows[i][bomb] or rows[i][1]<=rows[i][poison] or damage<rows[i][1]+rows[i][3] for i in others):return False
    w=last.family.r3.ordinary.observer().inspect(env);actors=w['rows']
    return (w['steps']==source.engine_steps and w['turn_ended'] and not any(w[k] for k in ('in_battle','undecided','alive','queue','card_queue'))
            and w['physical_order']==[0,1,2] and len(actors)==3 and
            all(m['id']=='DARKLING' and not any(m[k] for k in ('hp','targetable','escaping','will_escape'))
                and m['max']==rows[i][2] and m['half_dead']==(i!=final) for i,m in enumerate(actors))
            and all(not m['powers'] for i,m in enumerate(actors) if i!=final)
            and actors[final]['powers'].get('POISON',0)==rows[final][poison]-1)

def install(engine):
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        before=owner._prior;f=old(source)
        if (not before or f.page!='REWARD_UNVERIFIED' or source.done or owner._reward is not None
                or before.engine_steps+1!=source.engine_steps or not settled(before,source,owner._provider.backend._env)):return f
        w=source.state.vector;ids=dict(ordinary.room.game.relics(w))
        if ordinary.room.ECTO in ids or not {ordinary.room.SOZU,ordinary.cards.WHEEL}.issubset(ids):return f
        try:owner._reward=ordinary.Physical(owner._provider,owner._delegate,0,False)
        except Unsupported:return f
        return old(source)
    owner._capture=capture
    return engine

project=ordinary.project
