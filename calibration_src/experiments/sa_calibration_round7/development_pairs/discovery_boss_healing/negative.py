from tempfile import TemporaryDirectory
from . import session,edition
from .sources import HERE,cases,campaign
from ..following_combat.capture import replay
from ...death_family.thief_rewards.observation.build import build

def run():
    case=next(c for c in cases() if c['index']==4939)
    e,_,_=replay(edition,case['job'],case['prefix'])
    env=e._source._env;reader=session.kernel()
    assert reader.pending(env)
    with TemporaryDirectory() as temp:mutate=build(temp,HERE/'controls.cpp','_r7_discovery_queue_negatives')
    outcomes={}
    for n in (-5,4,5,6):
        cloned=env.clone();mutate.replace(cloned,n);outcomes[str(n)]=reader.pending(cloned)
    assert outcomes=={'-5':False,'4':False,'5':True,'6':False}
    assert reader.pending(env)
    campaign.write(HERE/'NEGATIVE.json',dict(queue=outcomes,negative_controls=['gain block 5','heal 4','heal 6'],positive='heal 5',
            original_clone_unchanged=True))
if __name__=='__main__':run()
