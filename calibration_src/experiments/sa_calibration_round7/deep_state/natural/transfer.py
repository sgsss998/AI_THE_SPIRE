from time import monotonic
from .run import HERE,read,write
from .public_deep import game
SEEDS=[5369529422327208132,2185838190025345468,2730160568601386960,9151088370320151150,9078348180724918909,
       8512621717630147792,7231314038664600512,6813558160267332343,6617860619537731178,5774402789636701990,
       54072728,5257878323317610457]

def run():
    folder=HERE/'transfer';folder.mkdir(exist_ok=True);summary=folder/'RESULT.json'
    rows=read(summary) if summary.exists() else []
    for policy in ('early_fights','boss_swap'):
        for seed in SEEDS:
            if any(x['seed']==seed and x['policy']==policy for x in rows):continue
            t=monotonic();q=game(seed,policy)
            write(folder/f'{seed}-{policy}.json',q)
            row=dict(seed=seed,policy=policy,peak=q['peak'],reason=q['reason'],end=q['end']['scene'],hp=q['end']['hp'],
                     inputs=len(q['actions']),run_seconds=q['seconds'],including_replay_seconds=round(monotonic()-t,2))
            rows.append(row);write(summary,rows);print(row,flush=True)
if __name__=='__main__':run()
