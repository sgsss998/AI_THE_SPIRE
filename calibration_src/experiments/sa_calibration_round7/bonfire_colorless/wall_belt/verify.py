from concurrent.futures import ProcessPoolExecutor
import gzip,json
from pathlib import Path
from experiments.wing_removal_640.session import current_deck
from experiments.reward_mask_parity193.verify import retail
from experiments.policy_grid_integration.verify import ARCHIVE
from experiments.sa_calibration_round6.reference import read,write,sha
from ...grids.verify import step
from ..verify import keys,HERE as BONFIRE
from . import candidate
HERE=Path(__file__).resolve().parent
def jobs():
    for rec in read(BONFIRE/'MIXED.json')['records']:
        points=[q for q in rec['cases'] if q['now']['page'].startswith('WALL_REMOVE_')]
        if not points:continue
        with gzip.open(BONFIRE.parent/'runs/discovery-mix-1000-v46'/rec['shard'],'rt') as f:
            record=next(r for r in map(json.loads,f) if r['seed']==rec['seed'])
        for q in points:
            for slot,name in enumerate(q['now']['belt']):
                if name:yield record,q,slot
def branch(data):
    record,point,slot=data;e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(record['seed'])
    for a in record['actions'][:point['step']]: f=step(s,f,a)
    assert f.page==point['now']['page'] and not f.action_gaps and f.policy_mask==f.supported_actions
    assert keys(f)==point['now']['legal'] and 105+slot in keys(f) and not any(i in range(70,105) for i in keys(f))
    deck=current_deck(e);old=f
    f=step(s,f,105+slot)
    expected=list(old.state.vector[17:22]);expected[slot]=0
    assert tuple(expected)==f.state.vector[17:22] and old.page==f.page and current_deck(e)==deck
    assert old.state.vector[:3]==f.state.vector[:3] and f.engine_steps==old.engine_steps+1
    assert f.policy_mask==f.supported_actions and 105+slot not in keys(f)
    if f.page=='WALL_REMOVE_GRID':
        f=step(s,f,110)
        assert f.page=='WALL_REMOVE_PREVIEW'
    if f.page=='WALL_REMOVE_PREVIEW':
        chosen=e._wing.positions[e._wing.selected];f=step(s,f,173)
        assert f.page=='WALL_REMOVE_GRID' and current_deck(e)==deck
        j=e._wing.positions.index(chosen);f=step(s,step(s,f,110+j),172)
        assert f.page=='WALL_REMOVE_LEAVE' and current_deck(e)==deck[:chosen]+deck[chosen+1:]
    f=step(s,f,110)
    assert f.state.vector[6]==5 and keys(f)
    return dict(seed=record['seed'],step=point['step'],phase=old.page,slot=slot,potion=point['now']['belt'][slot],
                before=old.state.vector[17:22],after=f.state.vector[17:22],legal_before=keys(old),reached_map=True)
def main():
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(branch,jobs()))
    proof=retail();registry=read(BONFIRE.parent/'grid_controls/ORIGINAL.json')
    cases=[c for c in registry['cases'] if c['origin']=='living_wall']
    assert len(cases)==3 and all(c[1] is False and c[2] is (c[0]!='Potion Slot') for r in cases for f in r['frames'] for c in f['potions'])
    for name,digest in registry['sources'].items():assert sha(ARCHIVE/name)==digest
    write(HERE/'RESULT.json',dict(version=candidate.interface_signature().state_sha256,native=cases,classes=proof,branches=rows))
    print(len(rows))
if __name__=='__main__':main()
