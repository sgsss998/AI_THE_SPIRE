from pathlib import Path
import json
from ...death_family import session as battle
from ...grids.verify import step
from ...wall.verify import legal
from ..following_combat.capture import replay
from ..hexaghost_terminal import edition as parent
from .register import HERE

def brief(e,f):
    raw=e._raw;w=battle.r3.ordinary.observer().inspect(e._source._env)
    return dict(hp=f.state.vector[0],floor=f.state.vector[3],scene=list(f.state.vector[3:10]),page=f.page,actions=legal(f),gaps=f.action_gaps,
                raw_bindings=[(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings],source=list(raw.raw_base[993:1149]),
                lower_mask=[i for i,b in enumerate(raw.backend_mask) if b],rows=w,
                selection=raw.choice_metadata['selection']['task_name'])
def cases():return json.loads((HERE/'REGISTERED.json').read_text())['cases']
def run():
    results=[]
    for case in cases():
        try:
            e,s,f=replay(parent,case['job'],case['prefix'][:-1]);a=case['prefix'][-1];before=brief(e,f);f=step(s,f,a)
            after=brief(e,f);item=dict(seed=case['seed'],index=case['index'],old_step=len(case['prefix']),action=a,before=before,after=after)
        except Exception as exc:item=dict(seed=case['seed'],index=case['index'],reason=repr(exc))
        results.append(item)
        print(item['index'],item.get('reason') or (f.page,len(legal(f)),f.action_gaps,after['rows']['input']),flush=True)
    (HERE/'BASELINE.json').write_text(json.dumps(dict(parent=parent.interface_signature().state_sha256,cases=results),indent=2)+'\n')
if __name__=='__main__':run()
