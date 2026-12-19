from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ...event_results.session import deck,relics
from ...episode import option_row
from . import candidate as ed
from .session import implant
HERE=Path(__file__).resolve().parent
def test(case):
    name,take=case;q=read(SEARCH/'keys_beyond'/f'{name}.json');e,s,f=at(ed,q['seed'],q['actions'])
    assert f.page=='COMBAT_REWARD' and deck(f.state.vector)[-1]==(implant.PARASITE,0)
    v=f.state.vector;before=deck(v);wallet=v[2];money=option_row(v,110)[1];f=step(s,f,110)
    assert deck(f.state.vector)==before and f.state.vector[2]==wallet and f.state.vector[12:15]==(1,1,1)
    if take is not None:
        a=next(j for j,b in enumerate(f.supported_actions) if b and (row:=option_row(f.state.vector,j)) and row[0]==15)
        f=step(s,f,a);r=option_row(f.state.vector,110+take);f=step(s,f,110+take);assert deck(f.state.vector)==before+((r[1],r[2]),)
    f=step(s,f,171);assert f.state.vector[6]==5 and relics(v)==relics(f.state.vector)
    return dict(source=name,original_prefix=len(q['actions']),nominal=money,wallet=wallet,added_curse=before[-1],chosen_row=take,keys=f.state.vector[12:15])
def run():
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(test,[('r110-m111',None),('r110-m111',0),('r110-m111',1),('r112-m111',2)]))
    write(HERE/'RESULT.json',dict(original='deep_state/box_rewards/RESULT.json and deep_state/ecto_boss/RESULT.json',paths=rows))
if __name__=='__main__':run()
