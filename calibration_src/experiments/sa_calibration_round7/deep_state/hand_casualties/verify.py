from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ... import campaign as io
from ...regression import digest
from ...combat_edges.last_stops.choices.session import cards
from ...combat_edges.residual.session import old as family
from ...grids.verify import step
from . import candidate
from .paths import example
from .survey import HERE

def rules():
    result={}
    for name,need in {
        'actions.unique.NightmareAction#update':('HandCardSelectScreen.open','NightmarePower.<init>','CardGroup.addToHand'),
        'powers.NightmarePower#atStartOfTurn':('MakeTempCardInHandAction','amount:I'),
        'cards.red.Warcry#use':('DrawCardAction','PutOnDeckAction'),
        'actions.common.PutOnDeckAction#update':('HandCardSelectScreen.open','selectedCards','moveToDeck'),
    }.items():
        op='\n'.join(next(iter(dump((name,))[name.split('#')[0]].values())))
        assert all(x in op for x in need)
        result[name]=sha256(op.encode()).hexdigest()
    return result

def branch(job):
    row,j=job;engine,game,frame,line,changed=example(row);before=cards(engine);n=len(before[0]);mask=lambda f:{a for a,z in enumerate(f.supported_actions) if z}
    assert frame.policy_mask==frame.supported_actions and mask(frame)==set(range(110,110+n))
    # Undo the first selection, replace one pick by a different occurrence, then confirm the requested item.
    peek=step(game,frame,110)
    assert mask(peek)=={*range(110,110+n-1),172,179} and peek.policy_mask==peek.supported_actions
    frame=step(game,peek,179)
    first=engine._remaining_menu.layout.remaining.index(j)
    peek=step(game,frame,110+first)
    frame=step(game,peek,110)
    assert engine._remaining_menu.layout.selected!=(j,)
    first=engine._remaining_menu.layout.remaining.index(j)
    frame=step(game,frame,110+first)
    assert engine._remaining_menu.layout.selected==(j,) and cards(engine)==before
    layout=engine._remaining_menu.layout
    selected=before[0][j];remaining=tuple(before[0][k] for k in layout.remaining)
    task=engine._remaining_menu.task
    initial_hp=frame.state.vector[0];rows=family.r3.ordinary.rows(frame.state.vector)
    state=step(game,frame,172)
    actual=cards(engine)
    if task=='NIGHTMARE':
        assert actual[0]==remaining+(selected,) and actual[3][-1][:3]==selected[:3] and actual[4][-1]==3
        assert actual[2]==before[2]
    else:
        assert task=='WARCRY' and actual[2]==before[2]+(selected,) and actual[0]==remaining
        assert rows[1][1:4]==(0,14,0)
    assert initial_hp==state.state.vector[0] and not state.action_gaps and mask(state)
    if task=='WARCRY':assert family.r3.ordinary.rows(state.state.vector)[1][3]==0
    return dict(seed=row['seed'],task=task,occurrence=j,physical_id=selected[1],card=engine._source._backend.CARD_IDS[selected[0]-1],
                hash=digest(line),translations=changed,initial_rows=[list(r[:7]) for r in rows if r[0]],
                complete_hand=len(before[0]),after=sorted(mask(state)),settled=task,drawn_top=actual[2][-1][1],queued_amount=actual[4][-1] if actual[4] else 0)

def main():
    records=io.read(HERE/'BASELINE.json')
    jobs=[(r,j) for r in records for j in range(4 if r['seed']==6865764266203531324 else 3)]
    with ProcessPoolExecutor(2) as workers: completed=list(workers.map(branch,jobs))
    result=dict(retail=RETAIL,source_methods=rules(),cases=completed)
    io.write(HERE/'RESULT.json',result)
    print(len(completed),flush=True)
if __name__=='__main__':main()
