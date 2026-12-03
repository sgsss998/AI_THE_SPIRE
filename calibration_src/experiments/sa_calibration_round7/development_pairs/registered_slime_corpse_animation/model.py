"""Record actor order, powers, targetability, physical card piles, legal inputs and random counters."""
from .original import HERE,base
from ..registered_louse_strike_clock import edition as parent
from ..registered_round23_corpse_clock import model as observe,paired

def run(module=parent,name='MODEL'):
    report=paired.read(parent.HERE/'originals/27.json.gz')
    e=module.make_engine();s=module.make_session(e);f=s.reset(report['seed']);states={}
    for row in report['rows']:
        i=row['index'];a=row['public_action'];watched=141<=i<=145 or 193<=i<=196
        if watched:
            print('capture',i,'before',f.page,flush=True);states[i]=dict(before=observe.snapshot(e,f),public_action=a)
        if a is not None:f=observe.step(s,f,a)
        if watched:
            print('capture',i,'after',f.page,flush=True);states[i]['after']=observe.snapshot(e,f)
    base.files.write(HERE/f'{name}.json',dict(edition=module.interface_signature().state_sha256,
          source=base.files.sha(parent.HERE/'originals/27.json.gz'),states=states,completed=len(report['rows'])))
    print(name,f.done,len(report['rows']))
if __name__=='__main__':run()
