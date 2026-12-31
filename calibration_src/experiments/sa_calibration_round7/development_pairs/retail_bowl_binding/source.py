from .branch import HERE,ORIGINAL,campaign
from ..following_combat.capture import step
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state import full
import json

def reached(module=full):
    original=[json.loads(s) for s in (ORIGINAL/'ACTIONS.jsonl').read_text().splitlines()]
    case=next(r for r in original if r['before']['raw']['game_state']['screen_state'].get('bowl_available'))
    log=campaign.read(ORIGINAL/'COMPARISON.json')
    engine=module.make_engine(original_sources=[]);session=module.make_session(engine)
    frame=session.reset(int(log['seed']))
    for row in log['rows'][:case['index']-1]:
        if row['status']=='presentation_ack' and row['public_action'] is None:continue
        assert row['status']=='executed' and row['public_action'] is not None,row['index']
        frame=step(session,frame,row['public_action'])
    return engine,session,frame,case

if __name__=='__main__':
    engine,s,f,case=reached();o=engine._inner.delegate._reward
    print(f.page,len(f.state.vector),type(o),f.action_gaps,o.bundle,o.rows,o.choices,o._actions, 'wire',[(i,x) for i,x in enumerate(o.p.mask146) if x], 'modelrows',[f.state.vector[j:j+6] for j in range(322,706,6) if f.state.vector[j]],flush=True)
