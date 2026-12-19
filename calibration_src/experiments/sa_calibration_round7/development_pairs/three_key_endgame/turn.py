"""Try alternate physical first-turn actions at the genuinely reached second boss."""
from tempfile import TemporaryDirectory
from pathlib import Path
import argparse
from .source import HERE,EXISTING,edition,sim,campaign,current
from ...deep_state.historical_routes.current.build_paths import segments

def build():
    src=(segments.sim.HERE/'battle.cpp').read_text().replace('../natural/beam.hpp',str(segments.sim.HERE.parent/'natural/beam.hpp'))
    src=src[:src.index('static py::dict choose')]+(HERE/'turn.cpp.inc').read_text()
    with TemporaryDirectory() as temp:
        cpp=Path(temp)/'turn.cpp';cpp.write_text(src)
        return segments.sim.build(temp,cpp,'_r7_three_keys_first_turn')
def run(src,name,limit):
    path=HERE/src if (HERE/src).exists() else EXISTING/src
    line=campaign.read(path);actions=line['actions'][:];e,s,f=sim.at(edition,line['seed'],actions)
    solver=build();result=solver.search(e._source._env,limit)
    moves=result.pop('moves');error=None;start=len(actions)
    for marker,raw in moves:
        if solver.key(e._source._env)!=marker:
            error='Physical turn changed after public inputs';break
        for r in raw:
            menu=[a for a in sim.playable(e,s,r) if a is not None and f.supported_actions[a]]
            if not menu:error=dict(raw=r,reached=current(e,f));break
            actions.append(menu[0]);f=sim.step(s,f,menu[0])
        if error:break
    assert error is None,(name,error)
    assert int(f.state.vector[0])==result['hp']
    out=dict(source=src,seed=line['seed'],actions=actions,first=start,search=result,end=current(e,f),edition=edition.interface_signature().state_sha256,
        scope='Targeted cloned first-turn enumerations. Equivalent states and duplicate cards may be merged; search budget and depth are recorded.')
    campaign.write(HERE/(name+'.json'),out)
    print(name,start,len(actions),result,out['end']['hp'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('name');p.add_argument('--limit',type=int,default=500000)
    a=p.parse_args();run(a.source,a.name,a.limit)
