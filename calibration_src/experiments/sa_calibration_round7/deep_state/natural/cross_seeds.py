from .run import HERE,read,write,follow,replay
from .policies import SEEDS
from ..city_parties import candidate


def run():
    folder=HERE/'cross_seeds';folder.mkdir(exist_ok=True);summary=folder/'RESULT.json';rows=read(summary) if summary.exists() else []
    for width,flavor in ((70,52),(110,53)):
        for seed in (5049924155733480102,4565481097326346611,54073952,5014834162515420337,5257878323317610457,1486411216391137926):
            if any(r['seed']==seed and r['flavor']==flavor for r in rows):continue
            q=follow(seed,-width,0,flavor=flavor,edition=candidate,explicit_actions=[],opening_record={'receipts':[]},
                     defensive=True,commit_choices=True,boss_style=6)
            q['independent_replay']=replay(q);write(folder/f'{seed}-{flavor}.json',q)
            row=dict(seed=seed,flavor=flavor,width=width,started_at_neow=True,peak=q['peak'],end=q['end']['scene'],hp=q['end']['hp'],reason=q['reason'],inputs=len(q['actions']))
            rows.append(row);write(folder/'RESULT.json',rows);print(row,flush=True)
            if q['peak']>33:return
if __name__=='__main__':run()
