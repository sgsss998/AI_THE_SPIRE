"""Select a legal Neow boss swap, then plan city survival using only actions in the public mask."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
from .public_deep import choose_rooms
from .run import HERE,follow,read,replay,schema,write
from ..gremlin_leader.verify import step
from ...episode import option_row

DEFAULT='experiments.sa_calibration_round7.books_and_gifts'
RELIC={n+1:k for k,n in schema()['enums']['RelicId'].items()}
CARD={n+1:k for k,n in schema()['enums']['CardId'].items()}


def physical_swap(f,legal):
    if f.page=='NEOW_OFFERS':
        return next((a for a in legal if (row:=option_row(f.state.vector,a)) and row[:2]==(9,19)),None)


def game(seed,edition=DEFAULT,width=90,verify=True,cap=1800,priority=None):
    ed=import_module(edition) if isinstance(edition,str) else edition
    rooms=choose_rooms('early_fights')
    def select(f,legal):
        a=physical_swap(f,legal)
        return rooms(f,legal) if a is None else a
    q=follow(seed,-width,0,cap=cap,edition=ed,flavor=62,explicit_actions=[],opening_record={'receipts':[]},
             planned_rooms=priority(select) if priority is not None else select,commit_choices=True,defensive=True,boss_style=6)
    q['policy']='take_boss_swap';q['source']='Full game from Neow, no archived actions or seed-specific advice.'
    if verify:q['independent_replay']=replay(q)
    return q


def scout(seed,ed):
    e=ed.make_engine();s=ed.make_session(e);f=s.reset(seed,ascension=20,final_act=True)
    f=step(s,f,110);legal=[a for a,b in enumerate(f.supported_actions) if b]
    a=physical_swap(f,legal)
    if a is None:return {'seed':seed,'available':False}
    f=step(s,f,a);v=f.state.vector
    return dict(seed=seed,available=True,action=a,page=f.page,relics=[RELIC[int(x)] for x in v[32:112:2] if x],
                deck=[CARD[int(x)] for x in v[706:898:2] if x])


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--seed',type=int);parser.add_argument('--scout',type=int,default=0)
    args=parser.parse_args();ed=import_module(DEFAULT);out=HERE/'opening_portfolio';out.mkdir(exist_ok=True)
    if args.scout:
        rows=[scout(7311000000000000000+i,ed) for i in range(args.scout)]
        write(out/'SCOUT.json',rows)
        for q in rows:print(q['seed'],q.get('relics'),q.get('page'))
    elif args.seed is not None:
        q=game(args.seed,ed);write(out/f'run-{args.seed}.json',q);print(q['peak'],q['reason'],q['end']['hp'])
