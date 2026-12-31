from collections import deque
from pathlib import Path
import json,gzip
from ... import timed_encounters as base
from ... import campaign as io
from ...death_family import session as death
from ...combat_edges.last_stops.choices.session import cards
from ...grids.verify import step
from ...shop_range.audit import REL,POT
HERE=Path(__file__).resolve().parent
WANTED={8000024,6865764266203531324,1964709210374542430}
def rows():
    fixed=next((io.HERE/'regression').glob('3999c1*/games.jsonl.gz'))
    names=[fixed,*sorted((io.HERE/'runs/discovery-mix-10000-v57').glob('shard-*.gz'))]
    for p in names:
        for q in map(json.loads,gzip.open(p,'rt')):
            if q['seed'] in WANTED:yield q,p

def describe(e,f):
    raw=e._raw; v=f.state.vector; cardnames=e._source._backend.CARD_IDS
    visible=[(i,cardnames[int(v[1253+6*i])-1],list(v[1254+6*i:1259+6*i])) for i in range(10) if v[1253+6*i]]
    w=death.r3.ordinary.observer().inspect(e._source._env)
    m=getattr(e,'_remaining_menu',None)
    return dict(page=f.page,gaps=f.action_gaps,joint=e._current.page,public=[j for j,yes in enumerate(f.supported_actions) if yes],
                stage=v[:30],relics=[REL.get(n) for n in v[32:112:2] if n],belt=[POT.get(n) for n in v[17:22] if n],
                physical=cards(e),hand=visible,witness=w,ground=v[900:914],source=[i for i,x in enumerate(raw.backend_mask) if x],
                raw=[(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings],selected=dict(raw.choice_metadata['selection']),
                picker=(m.task if m else None),physical_row_ids=[r['id'] for r in w['rows']])

def run():
    found=[]
    for q,p in rows():
        e=base.make_engine();s=base.make_session(e);f=s.reset(q['seed'])
        line=q['actions'];samples=deque(maxlen=3);blocked=None
        for j,a in enumerate(line):
            if not f.supported_actions[a]:
                blocked=(j,a);break
            if j>=len(line)-3:samples.append(dict(action=a,frame=describe(e,f)))
            f=step(s,f,a)
        out=dict(seed=q['seed'],strategy=q.get('strategy'),source=str(p.relative_to(io.HERE)),actions=line,
                 old_reason=q['reason'],old_floor=q['engine_floor'],old_page=q['page'],blocked=blocked,neighbors=list(samples),after=describe(e,f))
        print(q['seed'],len(line),blocked,out['after']['public'],out['after']['physical_row_ids'],out['after']['gaps'],flush=True)
        found.append(out)
    assert {r['seed'] for r in found}==WANTED
    io.write(HERE/'BASELINE.json',found)
if __name__=='__main__':run()
