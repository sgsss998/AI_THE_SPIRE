from pathlib import Path
import json
from .. import arena,cultist_blast
from ....death_family import session as physical
from ....deep_state.natural import run as natural
HERE=Path(__file__).resolve().parent

def run():
    route=json.loads((arena.HERE/'ACT4_FURTHEST.json').read_bytes());e=cultist_blast.make_engine();s=cultist_blast.make_session(e);f=s.reset(route['seed'],ascension=20,final_act=True);out=[]
    for step,a in enumerate(route['actions']):
        if step in (248,249,454,455,461,462,594,595,621,622,716,717):
            w=physical.r3.ordinary.observer().inspect(e._source._env);v=f.state.vector
            out.append(dict(step=step,state=dict(hp=v[0],floor=v[3],turn=v[902],page=f.page,gaps=f.action_gaps,clock=f.engine_steps,legal=[i for i,x in enumerate(f.supported_actions) if x]),witness=w))
        f=natural.step(s,f,a)
    (HERE/'PHYSICAL.json').write_text(json.dumps(out,indent=2)+'\n');print([(x['step'],x['witness']['input'],x['witness']['queue'],x['witness']['card_queue'],x['witness']['turn_ended'],x['witness']['end_queued']) for x in out])
if __name__=='__main__':run()
