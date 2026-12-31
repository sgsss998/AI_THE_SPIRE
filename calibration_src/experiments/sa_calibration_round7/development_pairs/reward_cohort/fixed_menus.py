"""Reconstruct the fixed cohort's partial menus using its signed random process and full fingerprints."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import gzip,json
from .capture import physical
from ... import campaign
from ...episode import fingerprint
from ...wall.verify import legal,step

def inspect(item):
    module_name,row,job=item
    module=import_module(module_name)
    engine=module.make_engine(process_words=job['initial_words'],purchase_sound=job['shop_pitch'])
    session=module.make_session(engine)
    frame=session.reset(row['seed']);history=sha256();cases=[]
    for i,action in enumerate(row['actions']):
        history.update(fingerprint(frame))
        if frame.policy_mask is None:
            owner=engine._inner.delegate._reward
            state=frame.state.vector
            cases.append(dict(index=i,action=action,screen=frame.page,floor=int(state[3]),legal=legal(frame),reasons=frame.action_gaps,
                 after_selection=state[26:30],physical=physical(engine._raw),owner=type(owner).__qualname__ if owner else None,
                 shown_rows=[state[j:j+6] for j in range(322,706,6) if state[j]]))
        frame=step(session,frame,action)
    history.update(fingerprint(frame))
    assert frame.done == (row['reason'] in campaign.TERMINAL) and frame.state.vector[3]==row['engine_floor']
    assert len(cases)==row['incomplete_action_sets'] and history.hexdigest()==row['trace_sha256']
    assert session.process_record()==row['process_rng']
    return dict(seed=row['seed'],job=job,trace=history.hexdigest(),partial_menus=cases)

def run(module_name):
    module=import_module(module_name)
    root=campaign.HERE/'regression'/module.interface_signature().state_sha256
    manifest=campaign.read(root/'process-manifest.json');files=campaign.read(root/'RESULT.json')
    assert campaign.sha(root/'process-manifest.json')==files['registration_sha256']
    assert campaign.sha(root/'games.jsonl.gz')==files['archive_sha256'] and len(manifest['jobs'])==704
    with gzip.open(root/'games.jsonl.gz','rt') as f: rows=list(map(json.loads,f))
    work=[]
    for r,j in zip(rows,manifest['jobs'],strict=True):
        assert r['seed']==j['seed'] and r['repeat']['matched']
        if r['incomplete_action_sets']:work.append((module_name,r,j))
    with ProcessPoolExecutor(2) as pool:cases=list(pool.map(inspect,work))
    kinds=Counter(gap for c in cases for m in c['partial_menus'] for gap in m['reasons'])
    campaign.write(root/'PHYSICAL_PARTIAL_MENUS.json',dict(edition=module_name,archive=files['archive_sha256'],
                  registration=files['registration_sha256'],cases=cases,types=kinds))
    print(len(cases),sum(len(c['partial_menus']) for c in cases),dict(kinds),flush=True)
if __name__=='__main__':
    parser=ArgumentParser();parser.add_argument('edition');run(parser.parse_args().edition)
