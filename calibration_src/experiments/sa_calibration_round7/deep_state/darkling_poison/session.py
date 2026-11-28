"""Identify a three-Darkling victory when all three die to the same enemy turn's poison."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..darkling_loot import session as last

def poisoned(before,source,env):
    a,b=before.state.vector,source.state.vector
    if (a[4:10]!=(3,20,9,1,5,0) or b[6:10]!=(2,0,5,0) or a[3:6]!=b[3:6] or not b[0]
            or any(a[1149:1253]) or last.room.game.deck(a)!=last.room.game.deck(b)
            or list(dict(last.room.game.relics(a)))!=list(dict(last.room.game.relics(b)))):
        return False
    rows=last.family.r3.ordinary.rows(a)[:3]
    poison=last.family.STATUS['POISON']
    if any(r[0]!=last.ID or r[4:7]!=(0,0,1) or not 0<r[1]<=r[poison] for r in rows):
        return False
    proof=last.family.r3.ordinary.observer().inspect(env)
    actors=proof['rows']
    return (proof['steps']==source.engine_steps and proof['turn_ended'] and not any(
                proof[k] for k in ('in_battle','undecided','alive','queue','card_queue'))
            and proof['physical_order']==[0,1,2] and len(actors)==3
            and all(m['id']=='DARKLING' and not any(m[k] for k in ('hp','targetable','escaping','will_escape'))
                    and m['max']==rows[j][2] and m['half_dead']==(j<2) for j,m in enumerate(actors))
            and all(not m['powers'] for m in actors[:2])
            and actors[2]['powers'].get('POISON',0)==rows[2][poison]-1)

install=_local_dependencies(last.install,settled=poisoned)
