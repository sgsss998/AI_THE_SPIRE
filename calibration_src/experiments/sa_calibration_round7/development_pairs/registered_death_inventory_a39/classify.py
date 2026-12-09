from collections import defaultdict
from time import monotonic,sleep
from . import inventory
from ..registered_looter_terminal.audit import read_packed
from ..registered_retired_turns import session as retired

def group(case):
    s=case['summary'];before,after=case['before']['rows'],case['after']['rows']
    ordinary=before['physical_order']==list(range(len(before['rows']))) and after['physical_order']==before['physical_order']
    fixed=retired.identity(before)==retired.identity(after)
    dead=any(not m['targetable'] and m['max']>0 for m in before['rows'])
    if s['action']==170 and ordinary and fixed and dead and not s['new'] and after['turn']==before['turn']+1:
        return 'prior_corpse_next_turn'
    if (s['card']=='Dagger Throw' and s['after_choice']=='DISCARD' and fixed and not s['new'] and
            before['physical_order'] in ([0,-1,1,-1,2],[0,2,-1,-1,3])):return 'split_parents_dagger_discard'
    if s['new'] and ordinary:return 'new_casualty_with_ordinary_order'
    if s['new']:return 'new_casualty_with_split_or_extended_order'
    if not fixed:return 'changed_roster'
    if not ordinary:return 'retained_nontrivial_original_order'
    if s['after_choice'] or s['choice']:return 'existing_corpse_with_choice'
    return 'existing_corpse_on_ordinary_input'
def run():
    limit=monotonic()+1800;p=inventory.HERE/'INVENTORY.json'
    while not p.exists():
        if monotonic()>limit:raise RuntimeError('Missing full 35 input and physical receipts')
        sleep(4)
    db=inventory.previous.d;whole=db.read(p);sig=whole['signature'];groups=defaultdict(list)
    for record in whole['states']:
        i=record['index'];src=inventory.HERE/'states'/sig/f'{i:04}.json.gz'
        assert db.sha(src)==record['physical'];raw=read_packed(src)
        groups[group(raw)].append(i)
    assert sum(map(len,groups.values()))==35
    db.write(inventory.HERE/'GROUPS.json',dict(signature=sig,runner=whole['runner'],retail_comparison=False,
        inventory=db.sha(p),unique=35,groups={k:sorted(v) for k,v in groups.items()}))
    print([(k,len(v),sorted(v)) for k,v in groups.items()],flush=True)
if __name__=='__main__':run()
