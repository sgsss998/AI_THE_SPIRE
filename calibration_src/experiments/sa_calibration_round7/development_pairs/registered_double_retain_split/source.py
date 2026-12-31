"""Regenerate the original controlled starting position from the archived full fixed-policy input."""
from pathlib import Path
from hashlib import sha256
import gzip,json
from experiments.sa_calibration_round7.development_pairs.registered_dot81_three_fixes import edition
from experiments.sa_calibration_round7.development_pairs.registered_child_split_lifecycle import source as lifecycle
HERE=Path(__file__).resolve().parent

def run():
    route=json.load(gzip.open(HERE/'BASELINE_282.json.gz'))
    record=route['process_rng']
    assert route['determinism']['matched'] and len(route['actions'])==244 and not record['fixture_unknown']
    job=dict(index=282,seed=route['seed'],strategy=route['strategy'],process_rng=dict(source=record['source'],initial_words=record['process_initial_words'],shop_pitch=record['audible_purchase']))
    engine,session,frame=lifecycle.replay(edition,job,[])
    start=None
    for i,action in enumerate(route['actions']):
        vector=frame.state.vector
        if vector[4:9]==(1,20,9,1,7):
            rows=lifecycle.session.r3.ordinary.rows(vector)
            if ([r[0] for r in rows if r[0]]==[lifecycle.BOSS] and not engine._raw.hand_order.active and frame.page=='DELEGATED'):
                position=lifecycle.snapshot(engine,frame)
                if position['hidden']['rows'][0]['move_name'] in ('SLIME_BOSS_SPLIT','SLIME_BOSS_SLAM','SLIME_BOSS_GOOP_SPRAY'):
                    start=i;before=position;history=[]
            if start is not None:
                history.append(dict(n=i,action=action,page=frame.page,rights=[j for j,on in enumerate(frame.supported_actions) if on],
                    hp=vector[0],turn=vector[902],rows=[list(r[:10]) for r in rows if r[0]]))
        frame=lifecycle.step(session,frame,action)
    assert start==233 and frame.action_gaps==('unwitnessed_double_split_ancestry',)
    case=dict(job=job,index=282,signature=edition.interface_signature().state_sha256,start=start,before=before,end=frame.engine_steps,
        actions=route['actions'][start:],states=history,after=lifecycle.snapshot(engine,frame))
    path=HERE/'CASE_282.json';path.write_text(json.dumps(case))
    print(start,len(history),sha256(path.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':run()
