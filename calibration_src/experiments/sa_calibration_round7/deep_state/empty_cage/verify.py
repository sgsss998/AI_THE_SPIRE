from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..gremlin_leader.original import execute
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ...event_results.session import deck,relics
from . import candidate as ed,session
HERE=Path(__file__).resolve().parent
FILES=('keys_city/r112-m112.json','act_three_routes/r111-m110.json')
def check(arg):
    file,left,right,undo=arg;q=read(SEARCH/file);e,s,f=at(ed,q['seed'],q['actions'])
    v=f.state.vector;allrows=[i for i,b in enumerate(f.supported_actions) if b]
    assert len(allrows) in (19,24) and f.page==session.PAGE
    loc=lambda a:int(v[2684+a-110])-203
    if undo:
        f=step(s,f,left);assert f.state.vector[28]==1
        f=step(s,f,left);assert f.state.vector==v
    g=step(s,f,left);assert g.state.vector[28]==1 and g.state.vector[325+(left-110)*6]==1
    assert deck(g.state.vector)==deck(v)
    h=step(s,g,right);w=h.state.vector
    assert deck(w)==tuple(c for j,c in enumerate(deck(v)) if j not in (loc(left),loc(right)))
    assert w[:6]==v[:6] and relics(w)==relics(v) and w[12:22]==v[12:22] and h.supported_actions[171]
    k=step(s,h,171);assert k.state.vector[4]==v[4]+1 and k.state.vector[6]==5 and k.state.vector[12:15]==v[12:15]
    return dict(input=file,controls=(left,right),permanent_positions=(loc(left),loc(right)),deselect_checked=undo,choice_count=len(allrows),remaining=len(deck(w)))
def run():
    text=execute(HERE/'RetailCage.java','RetailCage',('relics.EmptyCage','rooms.MonsterRoom'));assert 'CAGE\t3 choices including' in text
    methods=dump(('relics.EmptyCage',))['relics.EmptyCage'];assert any('CardGroup.removeCard' in x for x in methods['deleteCards(Ljava/util/ArrayList;)V'])
    cases=[(FILES[0],110,111,True),(FILES[0],111,110,False),(FILES[0],128,110,False),(FILES[0],110,128,False),
           (FILES[1],110,133,True),(FILES[1],133,110,False),(FILES[1],113,120,False),(FILES[1],120,113,False)]
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(check,cases))
    write(HERE/'RESULT.json',dict(original=RETAIL,retail_on_equip=text.strip(),physical_select_and_settle=rows,bottled_gameplay='Original offers bottled cards. Current adapter leaves this combination uncertified.'))
if __name__=='__main__':run()
