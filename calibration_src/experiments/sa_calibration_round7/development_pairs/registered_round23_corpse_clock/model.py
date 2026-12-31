"""Inspect the private actor objects and public fields at the three actual decision sequences."""
import gzip,json
from .original import HERE,files
from ..registered_turns_and_wheel import edition,run as parent
from ..registered_death_lifecycle import horn
from ..registered_hand_bottle_rules.bark import souls
from ..act_two_registered_grids.paired import fork_test
from ..following_combat.capture import step

def snapshot(e,f):
    v=f.state.vector;obs=horn.family.r3.ordinary.observer().inspect(e._source._env);names=horn.family.STATUS
    public=[]
    for idx in range(5):
        j=993+idx*52;row=v[j:j+52]
        if row[0]:public.append(dict(head=row[:10],powers={k:int(row[n]) for k,n in names.items() if row[n]}))
    return dict(page=f.page,stats=v[:10],resources=v[900:903],actors=public,backend=obs,flights=souls.decode(v),legal=[i for i,y in enumerate(f.supported_actions) if y],
                gap=f.action_gaps,engine_steps=f.engine_steps,cards=horn.cards(horn.backend(e._source._env)),rng=horn.moves(horn.backend(e._source._env)))

def wait(e,s,f):
    w=step(s,f,223);return snapshot(e,w)

def run(module=edition,name='MODEL'):
    report=json.loads(gzip.decompress((parent.HERE/'originals/23.json.gz').read_bytes()))
    e=module.make_engine();s=module.make_session(e);f=s.reset(report['seed']);states={}
    for row in report['rows']:
        i=row['index'];a=row['public_action']
        if i in (91,92,93,94,112,113,114,115,123,124,125,129,130,131,132):states[i]=dict(before=snapshot(e,f),public_action=a)
        if i in (93,114) and f.supported_actions[223]:states[i]['wait']=fork_test(wait,e,s,f)
        if a is not None:f=step(s,f,a)
        if i in states:states[i]['after']=snapshot(e,f)
    files.write(HERE/f'{name}.json',dict(edition=module.interface_signature().state_sha256,source=files.sha(parent.HERE/'originals/23.json.gz'),states=states,completed=len(report['rows'])))
    print(name,[(i,x['before']['flights']) for i,x in states.items() if x['before']['flights'] is not None],f.done,flush=True)
if __name__=='__main__':run()
