"""Capture both physical states of each action entering a hand decision around an existing corpse."""
from concurrent.futures import ProcessPoolExecutor
import json,gzip,sys
from pathlib import Path
from ..registered_death_queue_families import survey
from ..registered_chests_and_transforms import edition
from ..registered_liquid_return_family.source import snapshot
from ..following_combat.capture import replay,step
HERE=Path(__file__).resolve().parent
def run(i):
    c=next(x for x in survey.d.read(survey.HERE/'SOURCE_48.json')['cases'] if x['index']==i)
    p=survey.old.NEW/c['path'];assert survey.d.sha(p)==c['route']
    actions=json.loads(gzip.decompress(p.read_bytes()))['row']['actions']
    e,s,f=replay(edition,c['job'],actions[:-1])
    def read(frame):
        return dict(snapshot(e,frame), page=frame.page,gaps=frame.action_gaps,choice={k:v for k,v in e._raw.choice_metadata['selection'].items() if isinstance(v,(bool,int,float,str,tuple))},
                    public_all=[i for i,enabled in enumerate(frame.supported_actions) if enabled],physical_order=list(e._raw.hand_order.all))
    before=read(f);a=actions[-1];after=read(step(s,f,a))
    survey.d.write(HERE/f'CASE_{i}.json',dict(index=i,job=c['job'],route=c['route'],signature=edition.interface_signature().state_sha256,action=a,old=len(actions),before=before,after=after))
    print(i,after['rows']['physical_order'],after['rows']['alive'],after['choice']['task_name'],after['rows']['input'],after['physical_order'],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:])))
