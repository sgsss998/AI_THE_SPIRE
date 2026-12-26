from .policies import HERE,SEEDS,EDITION,game,write
from collections import Counter
from time import monotonic
def run():
    folder=HERE/'development8';folder.mkdir(exist_ok=True);rows=[];t=monotonic()
    for seed in (*SEEDS[:6],*SEEDS[-2:]):
        r=game(seed,'safe_route');write(folder/(str(seed)+'.json'),r)
        rows.append(dict(seed=seed,peak=r['peak'],hp=r['end']['hp'],inputs=len(r['actions']),reason=r['reason'],
                         scene=r['end']['scene'],replay=r['independent_replay']))
        print(rows[-1],flush=True)
        write(folder/'RESULT.json',dict(edition=EDITION,policy='safe_route',completed=len(rows),seconds=round(monotonic()-t,2),
              peak=max(x['peak'] for x in rows),act2=sum(x['peak']>=18 for x in rows),runs=rows))
if __name__=='__main__':run()
