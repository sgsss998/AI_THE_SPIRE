"""Recognize a completed trio when the last live Darkling has died beside two regrowing partners."""
from experiments.reward_ui_adapter.adapter import Unsupported
from ..implant_loot import session as prior
from ...death_family import session as family
from ...development_rewards.late_gaps import box_ecto
from ..blocked_loot import session as pair
room=box_ecto.room
ID=family.MONSTERS['DARKLING']+1

def settled(before,source,env):
    a,b=before.state.vector,source.state.vector
    if (a[4:10]!=(3,20,9,1,5,0) or b[6:10]!=(2,0,5,0) or a[3:6]!=b[3:6] or not b[0]
            or any(a[1149:1253]) or room.game.deck(a)!=room.game.deck(b)
            or list(dict(room.game.relics(a)))!=list(dict(room.game.relics(b)))):return False
    rows=family.r3.ordinary.rows(a)[:3];alive=[i for i,r in enumerate(rows) if r[6]]
    if (not all(r[0]==ID for r in rows) or len(alive)!=1 or rows[alive[0]][1]<=0
            or any(not row[5] or row[1] for j,row in enumerate(rows) if j not in alive)):return False
    proof=family.r3.ordinary.observer().inspect(env);actors=proof['rows']
    return (proof['steps']==source.engine_steps and not any(proof[k] for k in ('in_battle','undecided','alive','queue','card_queue'))
            and proof['physical_order']==[0,1,2] and len(actors)==3
            and all(m['id']=='DARKLING' and not any(m[k] for k in ('hp','targetable','escaping','will_escape'))
                    and m['max']==rows[j][2] and m['half_dead']==(j not in alive) for j,m in enumerate(actors)))

def install(engine):
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        before=owner._prior;f=old(source)
        if (not before or source.done or f.page!='REWARD_UNVERIFIED' or owner._reward is not None
                or before.engine_steps+1!=source.engine_steps or not settled(before,source,owner._provider.backend._env)):return f
        v=source.state.vector;ids=dict(room.game.relics(v))
        if room.ECTO not in ids:return f
        try:
            if room.SOZU in ids:owner._reward=pair.Dual(owner._provider,owner._delegate)
            else:owner._reward=box_ecto.Blocked(owner._provider,owner._delegate,groups=2 if room.cards.WHEEL in ids else 1,purses=1)
        except Unsupported:return f
        return old(source)
    owner._capture=capture;return engine
