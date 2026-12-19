"""Identify the actual card-selection source for each of eight registered missing grids."""
import gzip,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from ..registered_reward_and_descendants import recheck, edition
from ..registered_permanent_grids.capture import snapshot
from ..following_combat.capture import replay,step,legal
from silent_env.observation import schema

HERE=Path(__file__).resolve().parent
files=recheck.campaign
def run_case(pair):
    case,job=pair
    folder=recheck.HERE/'routes'/case['signature'];trace=folder/('%04d.json.gz'%case['index'])
    assert files.sha(trace)==case['trace']
    data=json.loads(gzip.decompress(trace.read_bytes()));actions=data['actions']
    e,s,f=replay(edition,job,actions[:-1])
    pre=snapshot(e,f)
    f=step(s,f,actions[-1])
    after=snapshot(e,f)
    assert f.page=='GRID_UNVERIFIED' and not legal(f)
    out=dict(index=case['index'],job=job,source=case['trace'],signature=case['signature'],actions=actions,before=pre,after=after)
    file=HERE/f"CASE_{case['index']}.json";files.write(file,json.loads(json.dumps(out,default=dict)))
    labels={v+1:k for k,v in schema()['enums']['Event'].items()}
    rid={v+1:k for k,v in schema()['enums']['RelicId'].items()}
    event=labels.get(pre['resources'][9])
    transition=[]
    if event is None and pre['page']!='BOSS_RELIC_PICKER':
        trace_engine,trace_session,fr=replay(edition,job,actions[:-5])
        for a in actions[-5:]:
            base=trace_engine._raw.raw_base
            transition.append(dict(floor=base[3],page=fr.page,action=a,event=labels.get(base[9]),physical_room=base[8]))
            fr=step(trace_session,fr,a)
    relic=None
    if pre['page']=='BOSS_RELIC_PICKER':
        selected=pre['choices'][actions[-1]-110]
        assert selected['kind_name']=='RELIC'
        relic=rid[selected['parameters'][0]]
    return dict(index=case['index'],old_floor=case['floor'],old_steps=case['decisions'],snapshot=files.sha(file),
        from_page=pre['page'],source_room=pre['resources'][8],event=event,relic=relic,recent=transition,
        select=after['selection'],sizes=len(after['choices']),last_actions=actions[-4:])

def run():
    src=recheck.HERE/'RECHECK.json';old=files.read(src);jobs={r['job']['index']:r['job'] for r in recheck.registration()}
    selected=[(r,jobs[r['index']]) for r in old['cases'] if r['page']=='GRID_UNVERIFIED' and r['reason']=='unsupported']
    assert len(selected)==8
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(run_case,selected))
    files.write(HERE/'SURVEY.json',dict(source=files.sha(src),cases=rows))
    print([(r['index'],r['event'],r['relic'],r['select']['grid_task_enum'],r['sizes']) for r in rows],flush=True)

if __name__=='__main__':run()
