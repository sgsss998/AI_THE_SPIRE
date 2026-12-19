"""Recreate the original positive control by replacing one potion before entering the actual campfire."""
from functools import lru_cache
from tempfile import TemporaryDirectory
from ... import campaign
from ...wall.verify import legal
from ..death_causes.blast import build
from ..following_combat.capture import replay,step
from . import edition
from .original import HERE,CASES

@lru_cache
def fixture():
    with TemporaryDirectory() as temp:
        return build(temp,HERE/'fruit_fixture.cpp','_r7_campfire_fruit_fixture')

def run():
    native=campaign.read(HERE/'RETAIL_886_fruit.json')
    case=campaign.read(CASES/'cases/886.json')
    actions=case['actions']
    e,s,f=replay(edition,case['job'],actions[:-2])
    old=list(e._source._env.observe())
    fixture().replace_first_fire(e._source._env)
    new=list(e._source._env.observe())
    assert [i for i,(x,y) in enumerate(zip(old,new)) if x!=y]==[17]
    f=step(s,f,actions[-2])
    assert list(f.state.vector[:3])==[24,66,118] and f.state.vector[17]==new[17]
    result=[]
    for i,aid in enumerate([110,173,110,111,173,112,70,172,None]):
        v=f.state.vector;orig=native['rows'][i]
        assert list(v[:3])==[orig['hp'],orig['max_hp'],orig['gold']]
        result.append(dict(page=f.page,actions=legal(f),gaps=f.action_gaps,resources=list(v[:3]),raw_belt=list(v[17:22])))
        if aid is None:break
        if aid not in legal(f):break
        f=step(s,f,aid)
    campaign.write(HERE/'FRUIT_MODEL.json',dict(native=campaign.sha(HERE/'RETAIL_886_fruit.json'),rows=result))
    print([(r['page'],r['gaps'],70 in r['actions'],r['resources']) for r in result],flush=True)
    assert len(result)==9
if __name__=='__main__':run()
