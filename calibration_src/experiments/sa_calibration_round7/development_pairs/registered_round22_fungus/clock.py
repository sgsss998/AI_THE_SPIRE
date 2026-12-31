"""Keep the original death timer distinct from playing Survivor or clicking a discard."""
from ..registered_battle_offer_belt import spores
from ..registered_round20_effects import session as old
from ...death_family import session as family

FUNGI = spores.FUNGI
SPIKE = family.MONSTERS['SPIKE_SLIME_M'] + 1


def observed(engine,b,action,n):
    if not (10<=action<20 and b.page==n.page=='DELEGATED' and not (b.done or n.done or b.action_gaps or n.action_gaps)
            and n.engine_steps==b.engine_steps+1):
        return
    x,y=b.state.vector,n.state.vector
    if x[3:10]!=y[3:10] or x[5:8]!=(20,9,1) or x[905]!=1 or y[905]!=1:
        return
    rows=family.r3.ordinary.rows
    old_rows,now=rows(x),rows(y)
    victim,remaining=old_rows[:2]
    if ([r[0] for r in old_rows] != [FUNGI,SPIKE,0,0,0] or [r[0] for r in now]!=[FUNGI,SPIKE,0,0,0]
            or not victim[6] or victim[1]<=0 or not remaining[6] or remaining[:8]!=now[1][:8] or remaining[10:]!=now[1][10:]
            or now[0][:7]!=(FUNGI,0,victim[2],0,1,0,0) or y[spores.VULNERABLE]!=x[spores.VULNERABLE]+2):
        return
    card=int(x[1253+6*(action%10)])
    if not card or engine._source._backend.CARD_IDS[card-1]!='Glass Knife':
        return
    powers=tuple(victim[10:])
    if not (now[0][10:]==powers and victim[21]>0 and victim[37]==2 and {i for i in range(10,52) if victim[i]}=={21,37}):
        return
    w=old.family.r3.ordinary.observer().inspect(engine._source._env)
    if (w['steps']!=n.engine_steps or w['input']!=1 or w['alive']!=1 or w['physical_order']!=[0,1]
        or any(w[k] for k in ('queue','card_queue','turn_ended','end_queued','over','has_specimen','has_horn'))
        or w['rows'][0]['powers']!={'STRENGTH':victim[21],'SPORE_CLOUD':2} or w['rows'][0]['targetable']
        or not w['rows'][1]['targetable']):
        return
    return spores.Clock(int(y[3]),0,tuple(now[0][:7]),powers)


def carries(clock,new):
    if not clock or not clock.matches(new) or new.action_gaps or new.policy_mask!=new.supported_actions:
        return False
    raw=new.state.vector
    at=clock.offset()+10
    return raw[1045]==SPIKE and raw[1051] and raw[at:at+42]==clock.powers
