"""Compare physically legal rest, chest and map decisions on established Act 2 routes."""
from argparse import ArgumentParser
from importlib import import_module
from .run import HERE,read,write,follow,replay
from .public_deep import choose_rooms
from ...episode import option_row
from ..city_parties import companion_build as ed


def choices(style):
    rooms=choose_rooms('early_fights')
    def choose(f,legal):
        v=f.state.vector;screen=int(v[6])
        if v[4]>=2 and screen==6 and 171 in legal:return 171
        if v[4]>=2 and screen==7 and 110 in legal :
            r=option_row(v,110)
            if r and r[:2]==(10,0):return 110
        if style%2 and v[4]>=2 and screen==1:
            # Leaving an optional city event preserves health and removes a known source of curses.
            event=v[9];names=EVENT
            opts=sorted(a for a in legal if 110<=a<166)
            if names.get(event) in {'CURSED_TOME','FORGOTTEN_ALTAR','MASKED_BANDITS','AUGMENTER','BEGGAR','THE_MAUSOLEUM','THE_NEST'} and len(opts)>1:
                return opts[-1]
        return rooms(f,legal)
    return choose

from silent_env.observation import schema
EVENT={i+1:n for n,i in schema()['enums']['Event'].items()}


def test(name):
    q=read(HERE/name);root=HERE/f"preserved-{q['seed']}-from{q['peak']}";root.mkdir(exist_ok=True)
    cutoff=q['milestones'][-1]['step'];rows=[]
    for width,style in ((72,1),(140,2),(38,1),(195,1),(90,2)):
        r=follow(q['seed'],-width,0,edition=ed,explicit_actions=q['actions'][:cutoff],opening_record={},
                 flavor=62,defensive=True,boss_style=6,commit_choices=True,planned_rooms=choices(style))
        r['independent_replay']=replay(r);write(root/f'w{width}.json',r)
        row=dict(width=width,seed=q['seed'],peak=r['peak'],hp=r['end']['hp'],end=r['end']['scene'],reason=r['reason'],inputs=len(r['actions']))
        rows.append(row);write(root/'RESULT.json',rows);print(row,flush=True)
        if r['peak']>33:break

if __name__=='__main__':
    args=ArgumentParser();args.add_argument('path');test(args.parse_args().path)
