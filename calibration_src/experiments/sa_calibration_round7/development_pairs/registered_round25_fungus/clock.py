"""Detect the same mixed-room spore death on either verified attack, using actual entities and powers."""
from ..registered_round22_fungus import clock as previous

FUNGI,SPIKE,spores=previous.FUNGI,previous.SPIKE,previous.spores
carries=previous.carries

def observed(engine,before,action,after):
    known=previous.observed(engine,before,action,after)
    if known or not 10<=action<20:return known
    if (before.page!='DELEGATED' or before.page!=after.page or before.done or after.done or
        before.action_gaps or after.action_gaps or after.engine_steps!=before.engine_steps+1):return
    x,y=before.state.vector,after.state.vector
    if x[3:10]!=y[3:10] or x[5:8]!=(20,9,1) or x[905]!=1 or y[905]!=1:return
    card=int(x[1253+6*(action%10)])
    if not card or engine._source._backend.CARD_IDS[card-1]!='Strike_G':return
    rows=previous.family.r3.ordinary.rows
    a,z=rows(x),rows(y)
    if ([m[0] for m in a]!=[FUNGI,SPIKE,0,0,0] or [m[0] for m in z]!=[FUNGI,SPIKE,0,0,0]
        or not a[0][6] or a[0][1]<=0 or not a[1][6] or z[1][:8]!=a[1][:8] or z[1][10:]!=a[1][10:]
        or z[0][:7]!=(FUNGI,0,a[0][2],0,1,0,0) or y[spores.VULNERABLE]!=x[spores.VULNERABLE]+2):return
    powers=tuple(a[0][10:])
    if tuple(z[0][10:])!=powers or [(i+10,n) for i,n in enumerate(powers) if n]!=[(23,1),(37,2)]:return
    fact=previous.family.r3.ordinary.observer().inspect(engine._source._env)
    if (fact['steps']!=after.engine_steps or fact['input']!=1 or fact['alive']!=1 or fact['physical_order']!=[0,1]
        or any(fact[k] for k in ('queue','card_queue','turn_ended','end_queued','over','has_specimen','has_horn'))
        or fact['rows'][0]['powers']!={'WEAK':1,'SPORE_CLOUD':2} or fact['rows'][0]['targetable']
        or not fact['rows'][1]['targetable']):return
    return spores.Clock(int(y[3]),0,tuple(z[0][:7]),powers)
