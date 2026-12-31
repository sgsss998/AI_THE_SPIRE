from pathlib import Path
from .observer import reader
from ... import campaign
from ..registered_encounters import edition
from ..joint_death_cases import source as old
from ..following_combat.capture import replay,step,legal

HERE=Path(__file__).resolve().parent
def at(index,module=edition):
    case=campaign.read(old.HERE/f'CASE_{index}.json')
    return replay(module,case['job'],case['prefix'][:-1])

def extract(index):
    case=campaign.read(old.HERE/f'CASE_{index}.json')
    e,s,f=at(index);prior=old.snap(e,f)
    mm=reader().current(e._source._env)
    f=step(s,f,170)
    final=old.snap(e,f)
    import json
    data=dict(index=index,job=case['job'],source=campaign.sha(old.HERE/f'CASE_{index}.json'),
              version=edition.interface_signature().state_sha256,actions=case['prefix'],previous=prior,move=mm,final=final)
    campaign.write(HERE/f'INPUT_{index}.json',json.loads(json.dumps(data,default=dict)))
    print(index,mm,prior['raw_rows'][0][:10],final['gaps'],flush=True)
if __name__=='__main__':
    for i in (759,1034):extract(i)
