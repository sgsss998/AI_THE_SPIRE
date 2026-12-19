"""Start before the original Boss divides, then retain all inputs up to its first large child's split."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
from ..registered_death_lifecycle import survey,capture
from ..registered_chests_and_transforms import edition
from ..registered_sentry_boundary.source import snapshot
from ..following_combat.capture import replay,step
from ...death_family import session
HERE=Path(__file__).resolve().parent
IDS=(1165,2261,2267,5691,6115,6361,6382,8100)
BOSS=session.MONSTERS['SLIME_BOSS']+1
def capture_one(i,module=edition):
    case=next(x for x in survey.campaign.read(survey.HERE/'SOURCE_52.json')['cases'] if x['index']==i);actions=capture.recover(case)
    e,s,f=replay(module,case['job'],[]);tag=None;states=[];start=0
    for j,a in enumerate(actions):
        v=f.state.vector
        if v[4:9]==(1,20,9,1,7) and not f.done:
            rows=session.r3.ordinary.rows(v)
            if sum(r[1]>0 for r in rows)==1 and rows[0][0]==BOSS and rows[0][1]>0 and not rows[1][0] and not e._raw.hand_order.active and f.page=='DELEGATED':
                before=snapshot(e,f)
                if before['hidden']['rows'][0]['move_name'] in ('SLIME_BOSS_SPLIT','SLIME_BOSS_SLAM','SLIME_BOSS_GOOP_SPRAY'):
                    start=j;tag=(j,before);states=[]
            if tag:states.append(dict(j=j,action=a,page=f.page,menu=[a for a,k in enumerate(f.supported_actions) if k],
                         native_roster=[list(r[:10]) for r in rows if r[0]],pieces=(*v[898:917],),input=v[904],raw=e._raw.packet_sha256))
        if not f.supported_actions[a]:
            raise ValueError((j+1,a,f.page,list(f.action_gaps)))
        f=step(s,f,a)
    assert tag and f.action_gaps==('death_boundary_unknown',) and len(states)>=2
    out=dict(case=case['route'],job=case['job'],index=i,signature=module.interface_signature().state_sha256,
             start=start,before=tag[1],end=f.engine_steps,actions=actions[start:],states=states,
             after=snapshot(e,f),final_vectors=[list(r) for r in session.r3.ordinary.rows(f.state.vector) if r[0]])
    survey.campaign.write(HERE/f'CASE_{i}.json',out);print(i,start,len(states),[(z['action'],z['page']) for z in states],flush=True)
def run(i):
    try:return capture_one(i)
    except ValueError as exc:
        from ..registered_inventory_controls import edition as old
        survey.campaign.write(HERE/f'DIVERGED_{i}.json',dict(index=i,new=edition.interface_signature().state_sha256,first_unavailable=list(exc.args[0])))
        return capture_one(i,old)

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:]) if len(sys.argv)>1 else IDS))
