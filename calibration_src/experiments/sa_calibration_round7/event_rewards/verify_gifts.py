from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import read,write,sha
from ..wall.verify import legal,step
from . import gift_candidate as cand, gifts, verify

HERE=Path(__file__).resolve().parent


def replay(r):
    seed=r['seed']
    game=cand.make_session()
    f=game.reset(seed)
    for a in r['actions']:
        f=step(game,f,a)
    gift=f.state.vector[32]
    assert gift in (gifts.HOUSE,gifts.BELL)
    kind='tiny_house' if gift==gifts.HOUSE else 'calling_bell'
    trace=[]
    if gift==gifts.BELL:
        assert f.page=='NEOW_BELL_CURSE_CONFIRM' and f.state.vector[6]==4 and legal(f)==[172]
        f=step(game,f,172);trace.append(172)
    assert f.page=='COMBAT_REWARD'
    while len(trace)<14:
        moves=legal(f)
        choices=[a for a in moves if 110<=a<170]
        aid=(choices[-1] if seed%2 else choices[0]) if choices else 171
        missed=[list(f.state.vector[i:i+6]) for i in range(322,382,6) if f.state.vector[i] and not f.state.vector[i+5]]
        f=step(game,f,aid);trace.append(aid)
        if aid==171:
            break
    assert f.state.vector[6]==5
    return dict(seed=seed,kind=kind,trace=trace,claimed_all=not missed,unclaimed=missed)


def main():
    rows=[r for r in verify.cases() if r['event']=='NEOW']
    with ProcessPoolExecutor(max_workers=2) as pool:
        result=list(pool.map(replay,rows,chunksize=8))
    counts=Counter((r['kind'],r['claimed_all']) for r in result)
    write(HERE/'GIFTS.json',dict(counts={k:{str(b):counts[k,b] for b in (False,True)} for k,_ in counts},
                                 runtime_sha256=sha(HERE/'gifts.py'),cases=result))
    print(counts)


if __name__=='__main__':
    main()
