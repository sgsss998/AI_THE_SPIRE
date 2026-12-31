"""Remove or transform each specific physical card and compare every draw with the original game."""
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,sha
from experiments.wing_removal_640.session import current_deck
from silent_env.action193 import choice_action
from silent_env.runtime import StaleFrameError
from ...death_family.verify import to,step
from ...wall.verify import legal
from ...grids.verify import probe
from ...grids.original import transformations
from ...grids.colorless import COLORLESS
from .. import sources
from . import candidate

def arrive(row):
    e,s,f=to(candidate,row['seed'],row['actions'])
    if f.page.endswith('_ACCEPT'):
        assert not f.action_gaps
        f=step(s,f,110)
    assert f.page=='PERMANENT_CARD_GRID' and not f.action_gaps
    return e,s,f

def branch(job):
    row,j=job;e,s,f=arrive(row);v=f.state.vector
    old=current_deck(e);picker=e._r7_picker;pos=picker.positions[j]
    names=e._source._backend.CARD_IDS;name=names[old[pos][0]-1]
    assert f.supported_actions[choice_action(j)] and int(v[2684+j])-203==pos
    rng=probe().audit(e._source._env)['all_rng'][6]
    a=choice_action(j)
    pre=step(s,f,a);assert pre.state.vector[325+6*j]==1 and current_deck(e)==old
    back=step(s,pre,173);assert back.state.vector==f.state.vector and legal(back)==legal(f) and current_deck(e)==old
    pre=step(s,back,a)
    discard=None
    if j==0 and pre.supported_actions[105]:
        discard=int(pre.state.vector[17]);pre=step(s,pre,105)
        assert pre.state.vector[17]==0 and pre.state.vector[28]==1 and current_deck(e)==old
    result=step(s,pre,172);assert result.page=='PERMANENT_CARD_LEAVE'
    try:step(s,pre,172)
    except StaleFrameError:pass
    else:raise AssertionError('Repeated the same physical selection')
    new=current_deck(e);mapped=step(s,result,110)
    expected=old[:pos]+old[pos+1:]
    if picker.task==1:assert new[:-1]==expected and new[-1][1:]==(0,0,False)
    else:assert new==expected
    maximum=max(1,v[1]-3) if name=='Parasite' else v[1]
    assert mapped.state.vector[6]==5 and current_deck(e)==new and mapped.state.vector[:3]==(min(v[0],maximum),maximum,v[2])
    return dict(seed=row['seed'],floor=int(v[3]),event=picker.label,chosen=name,deck_position=pos,physical_index=j,physical_face=old[pos],
                color='colorless' if name in COLORLESS else 'green',rng=[int(n)%(1<<64) for n in rng],
                replacement=names[new[-1][0]-1] if picker.task==1 else None,charged_hp=7 if picker.task==4 else 0,
                hp_and_wallet=mapped.state.vector[:3],post_game_map=True,discarded=discard)

def run():
    records=[r for r in sources.records() if r['page']=='GRID_UNVERIFIED']
    jobs=[(r,j) for r in records for j in range(len(arrive(r)[0]._r7_picker.positions))]
    with ProcessPoolExecutor(3) as pool:results=list(pool.map(branch,jobs))
    transformed=[r for r in results if r['replacement']]
    matches=transformations(transformed)
    for r,actual in zip(transformed,matches,strict=True):
        assert r['replacement']==actual,(r,actual)
        r['original_java']=actual
    write(sources.HERE/'grids/RESULT.json',dict(source=sha(sources.HERE/'grids/session.py'),results=results))
    print(len(results),len(transformed))
if __name__=='__main__':run()
