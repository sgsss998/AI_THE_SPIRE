"""A power potion already queued behind a physical Survivor discard opens after confirmation."""
from dataclasses import replace
from ...death_family import session as family
from ...combat_edges.last_stops.choices.session import cards
from ...nested_offers.session import available
from ...selection_inventory.card_potions.session import Kernel
from ...selection_inventory import belt
from ...shop_range.audit import POT,REL
WIRE=next(i for i,n in POT.items() if n=='POWER_POTION')
def witness(e,f):
    if f.done or f.page!='DELEGATED' or f.state.vector[5:8]!=(20,9,1) or set(f.action_gaps)-{'additional_hand_replacement_unverified'} or not f.supported_actions[172]:return None
    raw=e._raw;v=f.state.vector;order=raw.hand_order
    if (not order.active or len(order.selected)!=1 or len(order.remaining)!=1 or any(v[17:22])
            or [REL.get(w) for w in v[32:112:2] if w]!=['RING_OF_THE_SNAKE'] or not getattr(e,'_hand_potion_tags',False)
            or raw.choice_metadata['selection']['task_name']!='DISCARD'):return None
    env=e._source._env
    if [q for q in Kernel.queue(env) if q]!=[WIRE*6] or belt.kernel().autoplay(env):return None
    actor=family.r3.ordinary.observer().inspect(env);rs=actor['rows']
    if ([a['id'] for a in rs]!=['GREEN_LOUSE','RED_LOUSE','RED_LOUSE'] or actor['alive']!=1 or
        actor['physical_order']!=[0,1,2] or [r['targetable'] for r in rs]!=[False,False,True] or
        any(r['hp'] or r['block'] or r['half_dead'] or r['escaping'] for r in rs[:2])):return None
    piles=cards(e)
    if len(piles[0])!=2:return None
    return (f,piles,order.selected[0])

def matches(e,m,f):
    before,old,k=m;v=f.state.vector;a=before.state.vector
    if (f.page!='DELEGATED' or f.done or f.engine_steps!=before.engine_steps+1 or v[:17]!=a[:17] or any(v[17:22])
            or v[898:903]!=a[898:903] or v[1097:1149]!=a[1097:1149] or any(Kernel.queue(e._source._env))
            or belt.kernel().autoplay(e._source._env)):return False
    if any(a[n:n+10]!=v[n:n+10] for n in (993,1045)):return False
    now=cards(e)
    if now[0]!=old[0][:k]+old[0][k+1:] or now[2]!=old[2]:return False
    # Survivor moves itself to the discard pile after the chosen physical card.
    if now[1][:len(old[1])+1]!=old[1]+(old[0][k],):return False
    extra=now[1][len(old[1])+1:]
    return (len(extra)==1 and e._source._backend.CARD_IDS[extra[0][0]-1]=='Survivor'
            and bool(available(e,f,'POWER')))

def attach(owner,e):
    node=owner
    while not isinstance(node,family.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node)),None)
        if node is None:raise ValueError('Missing physical combat owner')
    pages=node.pages;previous=pages._publish;receipt=None
    def publish(f):
        nonlocal receipt
        old=receipt;prior=pages._source;out=previous(f);receipt=None
        if (old and old[0] is prior and getattr(pages,'_last_action',None)==172 and out.action_gaps==('death_boundary_unknown',) and matches(e,old[1],f)):
            val=list(out.state.vector);val[993:1097]=old[1][0].state.vector[993:1097]
            mask=tuple(i in (110,111,112,177) for i in range(len(out.supported_actions)))
            pages.phase=family.r3.phase.CLEAR
            out=pages._current=replace(out,state=replace(out.state,vector=tuple(val)),supported_actions=mask,policy_mask=mask,action_gaps=())
        probe=witness(e,out)
        if probe:receipt=(f,probe)
        return out
    pages._publish=publish
    return owner
