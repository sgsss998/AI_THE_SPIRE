from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ...event_results.session import relics,deck
from ...episode import option_row
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from . import candidate as ed
HERE=Path(__file__).resolve().parent
def row(f,kind):
    return next(i for i,b in enumerate(f.supported_actions) if b and (r:=option_row(f.state.vector,i)) and r[0]==kind)
def check(c):
    q=read(SEARCH/'after-beyond-green-after-f16-f33-290.json');e,s,f=at(ed,q['seed'],q['actions'])
    v=f.state.vector;assert f.page=='COMBAT_REWARD' and f.supported_actions[171]
    receipt=[]
    for label in c:
        v=f.state.vector;held=relics(v)
        if label=='skip':
            f=step(s,f,171);assert f.page=='BOSS_CHEST_ROOM' and f.state.vector[2]==16
        elif label=='gold':
            a=row(f,4);assert option_row(v,a)[1]==76
            f=step(s,f,a);assert f.state.vector[2]==16 and deck(f.state.vector)==deck(v)
        elif label=='potion':
            a=row(f,3);assert option_row(v,a)[1]==37
            f=step(s,f,a);assert f.state.vector[17]==37 and f.state.vector[2]==16
        else:
            f=step(s,f,row(f,15));a=110+int(label);r=option_row(f.state.vector,a);assert r[0]==1
            f=step(s,f,a);assert deck(f.state.vector)==deck(v)+((r[1],r[2]),)
        assert relics(f.state.vector)==held and f.state.vector[12:15]==(0,1,1)
        receipt.append(dict(operation=label,page=f.page,hp=f.state.vector[0],gold=f.state.vector[2],belt=f.state.vector[17:22],deck=f.state.vector[22]))
    return receipt
def run():
    methods=dump(('characters.AbstractPlayer',))['characters.AbstractPlayer']['gainGold(I)V'];assert any(x.endswith(' Ectoplasm') for x in methods[:3]) and any(x.endswith('RETURN') for x in methods[:11])
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(check,[('skip',),('gold','0','potion','skip'),('1','gold','skip'),('potion','2','gold','skip')]))
    write(HERE/'RESULT.json',dict(seed=7311000000000000021,original_game=RETAIL,source='Original AbstractPlayer.gainGold and Act II boss reward rules',actual_routes=rows))
if __name__=='__main__':run()
