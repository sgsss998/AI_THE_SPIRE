from pathlib import Path
from ..deep_state.natural.run import HERE as NATURAL,read,write,follow,replay
from . import candidate
HERE=Path(__file__).resolve().parent


def run():
    r=read(NATURAL/'chest_paths/accept-fight-76.json');line=r['actions'];rows=[]
    for width in (96,176,62,240):
        for map_action in (110,111):
            prefix=line+[110,171,map_action]
            q=follow(r['seed'],-width,0,flavor=52,edition=candidate,explicit_actions=prefix,defensive=True,commit_choices=True,boss_style=6)
            q['independent_replay']=replay(q);write(HERE/f'city-{map_action}-{width}.json',q)
            row=dict(width=width,first_map=map_action,peak=q['peak'],hp=q['end']['hp'],scene=q['end']['scene'],reason=q['reason'],steps=len(q['actions']))
            rows.append(row);write(HERE/'NATURAL.json',rows);print(row,flush=True)
            if q['peak']>33:return
if __name__=='__main__':run()
