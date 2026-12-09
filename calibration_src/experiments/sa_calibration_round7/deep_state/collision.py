from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.retail_map_layout193.later import route_fixture
from ..deep.entry import prepared
from ..death_family.thief_rewards.observation.build import build
from .. import shrine_choices as v10
from ..grids.verify import step

HERE=Path(__file__).resolve().parent


def branch(runtime,route,probe,face,intangible):
    e,s,f=prepared(runtime,35,lambda core:route.enter(core,4,1))
    previous=e._source._capture
    seen=[]
    def on_capture():
        if not seen and probe.facing(e._source._env):
            seen.append(True)
            probe.paired(e._source._env,face,intangible)
        return previous()
    e._source._capture=on_capture
    try:f=step(s,f,110)
    finally:del e._source._capture
    assert seen and probe.facing(e._source._env)==1+face
    return e,s,f


def explore():
    with TemporaryDirectory() as tmp:
        route=route_fixture(tmp);probe=build(tmp,HERE/'pair.cpp','_r7_deep_surrounded_pair')
        for capped in (False,True):
            refs=[branch(v10,route,probe,i,capped) for i in range(2)]
            for j in range(3):
                (e,s,f),(e2,s2,f2)=refs
                a,b=f.state.vector,f2.state.vector
                print(capped,j,[i for i,(x,y) in enumerate(zip(a,b)) if x!=y],a[993:1003],a[1045:1055],b[993:1003],b[1045:1055],flush=True)
                if not f.supported_actions[170] or not f2.supported_actions[170]:break
                refs=[(e,s,step(s,f,170)),(e2,s2,step(s2,f2,170))]


if __name__=='__main__':explore()
