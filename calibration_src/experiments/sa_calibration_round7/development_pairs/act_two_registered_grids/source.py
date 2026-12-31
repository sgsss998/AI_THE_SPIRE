"""Recover real decision boundaries and both original RNG words from uninterrupted opening replays."""
from pathlib import Path
from ... import campaign
from ...deep_events.augmenter import session as augment
from ...bonfire_colorless.library import session as library
from ..registered_permanent_grids import capture
from ..library_egg_belt import source as previous
from ..chest_forge_mushroom import edition as parent
from ..following_combat.capture import replay,step,legal

HERE=Path(__file__).resolve().parent
def case(index):return campaign.read(capture.HERE/f'CASE_{index}.json')
def before(index,module=parent):
    row=case(index)
    return replay(module,row['job'],row['actions'][:-1])
def run(i):
    row=case(i);e,s,f=before(i);v=f.state.vector;env=e._source._env
    rng=augment.reader().streams(env)[1] if i==1052 else library.reader().random_state(env)
    grid=step(s,f,row['actions'][-1]);snap=capture.snapshot(e,grid)
    assert grid.page=='GRID_UNVERIFIED' and not legal(grid) and snap['physical']==row['after']['physical'] and snap['deck']==row['after']['deck']
    end=augment.reader().streams(env)[1] if i==1052 else library.reader().random_state(env)
    data=dict(index=i,job=row['job'],archive=campaign.sha(capture.HERE/f'CASE_{i}.json'),parent=parent.interface_signature().state_sha256,
              prefix=len(row['actions']),stats=list(v[:5]),keys=list(v[12:15]),deck=snap['deck'],belt=snap['belt'],
              held=[[previous.relic_class(name),int(n)] for name,n in snap['relics']],relics=snap['relics'],
              rng=list(rng),end=list(end),physical=snap['physical'],page=snap['page'],gaps=snap['gaps'],
              offers=[[d['card_identity']['native_id'],int(d['parameters'][1])] for d in snap['choices']])
    campaign.write(HERE/f'SOURCE_{i}.json',data)
    print(i,data['rng'],data['end'],data['held'],flush=True)
if __name__=='__main__':
    for i in (1052,2353):run(i)
