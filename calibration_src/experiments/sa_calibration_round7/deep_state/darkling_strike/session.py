"""A lethal targeted Strike activates the selected Darkling's Corpse Explosion immediately."""
from experiments.reward_ui_adapter.adapter import Unsupported
from ..darkling_blast import session as blast
ordinary=blast.ordinary
last=blast.last

def target(before,a,backend):
    if before is None or not isinstance(a,int) or not 10<=a<40:return None
    v=before.state.vector
    if v[4:10]!=(3,20,9,1,5,0) or any(v[1149:1253]):return None
    slot,j=divmod(a-10,10);card=v[1253+6*j:1259+6*j]
    if not card[0] or backend.CARD_IDS[int(card[0])-1]!='Strike_G':return None
    rows=last.family.r3.ordinary.rows(v)[:3];victim=rows[slot];bomb=last.family.STATUS['CORPSE_EXPLOSION']
    if any(z[0]!=last.ID or z[4:7]!=(0,0,1) for z in rows) or victim[bomb]<=0:return None
    if victim[1]+victim[3]>6+3*(card[1]>0):return None
    if any(z[bomb] or z[1]+z[3]>victim[2]*victim[bomb] for i,z in enumerate(rows) if i!=slot):return None
    return slot

def settlement(before,source,slot,env):
    a,b=before.state.vector,source.state.vector
    if (b[6:10]!=(2,0,5,0) or a[3:6]!=b[3:6] or a[:2]!=b[:2] or not b[0] or
            last.room.game.deck(a)!=last.room.game.deck(b) or list(dict(last.room.game.relics(a)))!=list(dict(last.room.game.relics(b)))):return False
    w=last.family.r3.ordinary.observer().inspect(env);actors=w['rows'];rows=last.family.r3.ordinary.rows(a)
    final=max(i for i in range(3) if i!=slot)
    return (w['steps']==source.engine_steps and not any(w[k] for k in ('turn_ended','in_battle','undecided','alive','queue','card_queue'))
            and w['physical_order']==[0,1,2] and len(actors)==3
            and all(m['id']=='DARKLING' and not any(m[k] for k in ('hp','targetable','escaping','will_escape'))
                    and m['max']==rows[i][2] and m['half_dead']==(i!=final) for i,m in enumerate(actors))
            and all(not m['powers'] for i,m in enumerate(actors) if i!=final)
            and actors[final]['powers'].get('POISON',0)==rows[final][last.family.STATUS['POISON']])

def install(engine):
    owner=engine._inner.delegate;old=owner._capture;old_step=owner.step
    selected=None
    def step(a,*,frame_id,action_version):
        nonlocal selected
        with owner._lock:
            selected=target(owner._current,a,engine._source._backend)
            try:return old_step(a,frame_id=frame_id,action_version=action_version)
            finally:selected=None
    def capture(source):
        before=owner._prior;f=old(source)
        if (not before or f.page!='REWARD_UNVERIFIED' or source.done or owner._reward is not None
                or before.engine_steps+1!=source.engine_steps):return f
        env=owner._provider.backend._env
        if not (selected is not None and settlement(before,source,selected,env) or last.settled(before,source,env)):return f
        ids=dict(ordinary.room.game.relics(source.state.vector))
        if ordinary.room.ECTO in ids or not {ordinary.room.SOZU,ordinary.cards.WHEEL}.issubset(ids):return f
        try:owner._reward=ordinary.Physical(owner._provider,owner._delegate,0,False)
        except Unsupported:return f
        return old(source)
    owner._capture=capture;owner.step=step
    return engine

project=ordinary.project
