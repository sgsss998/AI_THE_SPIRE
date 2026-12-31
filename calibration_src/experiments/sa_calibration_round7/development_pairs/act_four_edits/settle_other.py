from .rebirth import edition
from .rebirth.continue_route import fight
from . import other_seed as other
from . import natural
def run():
    src='other-first-physical';g=natural.campaign.read(natural.HERE/(src+'.json'))
    while not g['end']['done']:
        e,s,f=natural.sim.at(edition,g['seed'],g['actions'])
        if not any(f.supported_actions):break
        if f.page=='SETUP_HAND' and f.supported_actions[172]:
            a=172;f=natural.sim.step(s,f,a);g['actions'].append(a)
            src='other-setup-'+str(len(g['actions']));g['end']=natural.current(e,f)
            natural.campaign.write(natural.HERE/(src+'.json'),g)
        target='other-settled-'+str(len(g['actions']))
        fight(src+'.json',target,'twins' if f.state.vector[3]==50 else 'awakened',43)
        new=natural.campaign.read(natural.HERE/(target+'.json'))
        if len(new['actions'])<=len(g['actions']):break
        src,g=target,new
    natural.campaign.write(natural.HERE/'OTHER_RESULT.json',dict(source=src+'.json',seed=g['seed'],steps=len(g['actions']),end=g['end']))
if __name__=='__main__':run()
