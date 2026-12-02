"""Test the extra draw or poison transfer against an executable no-relic copy of the turn."""
from ..registered_death_lifecycle import horn
from ..registered_ordinary_lethal import causal as direct
from ..registered_death_queue_families.barrier import ordinary
from ...shop_range.followup.effects import Sequence

ACTORS={'FUNGI_BEAST','SPIKE_SLIME_M','SNEAKY_GREMLIN','FAT_GREMLIN','SHIELD_GREMLIN','MAD_GREMLIN','GREMLIN_WIZARD'}
IDS={horn.family.MONSTERS[k]+1 for k in ACTORS}
def valid(w):
    return ordinary(w) and 2<=len(w['rows'])<=5 and all(m['id'] in ACTORS for m in w['rows']) and bool(w['has_horn'])!=bool(w['has_specimen'])
def changed(a,b):
    if (not valid(a) or not valid(b) or a['alive']!=b['alive']+1 or a['turn']+1!=b['turn'] or a['steps']+1!=b['steps']
            or [r[:2] for r in direct.roster(a)]!=[r[:2] for r in direct.roster(b)]):return
    new=[j for j,(m,n) in enumerate(zip(a['rows'],b['rows'])) if m['targetable']!=n['targetable']]
    if len(new)!=1:return
    j=new[0];victim=a['rows'][j];body=b['rows'][j];poison=victim['powers'].get('POISON',0)
    if not victim['targetable'] or body['hp'] or body['targetable'] or not 0<victim['hp']<=poison or 'CORPSE_EXPLOSION' in victim['powers']:return
    return j

def proof(copy,action,real):
    inspect=horn.family.r3.ordinary.observer().inspect
    a,b=inspect(copy),inspect(real);slot=changed(a,b)
    if slot is None or not copy.is_valid(action):return False
    is_horn=a['has_horn']
    removed=horn.editor().turn_off_horn(copy,copy.steps) if is_horn else direct.editor().counterfactual(copy,copy.steps,slot,True)
    if not removed or not copy.step(action):return False
    c=inspect(copy)
    if not ordinary(c) or c['turn']!=b['turn'] or c['alive']!=b['alive'] or direct.roster(c)!=direct.roster(b):return False
    x,y=horn.backend(real),horn.backend(copy)
    actual,control=horn.moves(x),horn.moves(y)
    if actual['ai']!=control['ai'] or actual['shuffle']!=control['shuffle'] or horn.card_reader().exhaust(real)!=horn.card_reader().exhaust(copy):return False
    u,v=real.observe(),copy.observe()
    if tuple(u[:900])!=tuple(v[:900]) or tuple(u[900:903])!=tuple(v[900:903]) or tuple(u[917:993])!=tuple(v[917:993]):return False
    if is_horn:
        if b['rows']!=c['rows'] or actual!=control:return False
        h,d,p=horn.cards(x)[:3];o,k,t=horn.cards(y)[:3]
        return t and h==o+t[-1:] and p==t[:-1] and d==k and direct.blast.counter().same_streams(real,copy)
    if horn.cards(x)!=horn.cards(y):return False
    # Selection occurs at the initial poison tick, before the remaining monsters act.
    # Accept only the measured transfer after the recipient has already taken its own poison tick.
    slots=[j for j,m in enumerate(b['rows']) if m['targetable']]
    stream=Sequence(control['card']);target=slots[stream.integer(len(slots))]
    if tuple(actual['card'])!=stream.state():return False
    for j,(m,n) in enumerate(zip(c['rows'],b['rows'])):
        if j==target:
            p=dict(m['powers']);p['POISON']=p.get('POISON',0)+a['rows'][slot]['powers']['POISON']
            if dict(m,powers=p)!=n:return False
        elif m!=n:return False
    return True
