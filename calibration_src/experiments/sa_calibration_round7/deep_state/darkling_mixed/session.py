"""Complete a poison victory with a mix of sleeping and still-live Darklings."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..darkling_loot import session as last


def settled(before,source,env):
    a,b=before.state.vector,source.state.vector
    if (a[4:10]!=(3,20,9,1,5,0) or b[6:10]!=(2,0,5,0) or a[3:6]!=b[3:6] or not b[0]
            or any(a[1149:1253]) or last.room.game.deck(a)!=last.room.game.deck(b)
            or list(dict(last.room.game.relics(a)))!=list(dict(last.room.game.relics(b)))):
        return False
    rows=last.family.r3.ordinary.rows(a)[:3]
    if any(r[0]!=last.ID for r in rows):return False
    alive=[i for i,r in enumerate(rows) if r[6]]
    poison=last.family.STATUS['POISON']
    if len(alive)!=2 or any(
            not (r[4:7]==(0,0,1) and 0<r[1]<=r[poison]) if i in alive else
            not (r[5:7]==(1,0) and r[1]==0) for i,r in enumerate(rows)):
        return False
    w=last.family.r3.ordinary.observer().inspect(env)
    actors=w['rows'];final=alive[-1]
    if (w['steps']!=source.engine_steps or not w['turn_ended'] or any(w[k] for k in ('in_battle','undecided','alive','queue','card_queue'))
            or w['physical_order']!=[0,1,2] or len(actors)!=3):return False
    return all(m['id']=='DARKLING' and not any(m[k] for k in ('hp','targetable','escaping','will_escape'))
               and m['max']==rows[i][2] and m['half_dead']==(i!=final)
               and (m['powers'].get('POISON',0)==rows[i][poison]-1 if i==final else not m['powers'])
               for i,m in enumerate(actors))

install=_local_dependencies(last.install,settled=settled)
