"""Try legal alternative rooms, event choices and recent combat actions on complete game histories."""
from argparse import ArgumentParser
from hashlib import sha256
from heapq import heappop,heappush
from importlib import import_module
from time import monotonic

from .run import HERE,follow,read,replay,write
from .public_deep import choose_rooms
from ..gremlin_leader.verify import step


def detours(sources,trials,edition,tag,width):
    started=monotonic();queue=[];seen=set();rows=[];best=(-1,-1)
    folder=HERE/tag;folder.mkdir(exist_ok=True)
    records=[read(HERE/name) for name in sources]
    seed=records[0]['seed']
    def insert(line,rank,detail):
        key=bytes(line)
        if key in seen:return
        seen.add(key)
        heappush(queue,(-rank,sha256(key).digest(),key,detail))
    def variations(record):
        target=record['peak'];actions=record['actions']
        for m in record['milestones']:
            if m.get('act')!=2 or 'legal' not in m or m['floor']<max(17,target-8):continue
            screen=m['screen'];floor=m['floor'];base=m['step']
            if screen not in (1,5,7,10):continue
            for a in m['legal']:
                if a==m['action'] or not 110<=a<=177:continue
                if screen in (1,5) and a>165:continue
                order={1:6,5:8,7:4,10:1}[screen]
                insert(actions[:base]+[a],floor*1.7+order+m['hp']*.095,
                       f"floor {floor} page {m['page']} screen {screen} action {a}")
        if record['reason']=='public_no_actions' and '/BATTLE/' in record['end']['scene']:
            e=edition.make_engine();s=edition.make_session(e);f=s.reset(seed,ascension=20,final_act=True)
            for i,a in enumerate(actions):
                if i>=len(actions)-6 and f.state.vector[7] and f.state.vector[6]==9:
                    alts=[z for z,b in enumerate(f.supported_actions) if b and z!=a and z<104]
                    for z in alts[:4]:
                        insert(actions[:i]+[z],target*1.7+9+(i-len(actions))*.55,
                               f'floor {target} turn {int(f.state.vector[9])} alternative combat {z}')
                f=step(s,f,a)
    for r in records:
        assert r['seed']==seed
        variations(r)
    while queue and len(rows)<trials:
        _,_,line,why=heappop(queue)
        r=follow(seed,-width,0,cap=1600,flavor=62,edition=edition,explicit_actions=list(line),opening_record={},
                 defensive=True,commit_choices=True,boss_style=6,planned_rooms=choose_rooms('early_fights'))
        end=r['end'];score=(r['peak'],end['hp'])
        row=dict(branch=why,peak=r['peak'],hp=end['hp'],scene=end['scene'],inputs=len(r['actions']),reason=r['reason'])
        rows.append(row);print(row,flush=True)
        if score>best:
            best=score;r['independent_replay']=replay(r);write(folder/f'best-f{score[0]}.json',r)
        variations(r)
        write(folder/'RESULT.json',dict(seed=seed,source=sources,edition=edition.__name__,width=width,
              attempts=len(rows),best=best,wall_seconds=round(monotonic()-started,2),results=rows))
        if r['peak']>=35:break


if __name__=='__main__':
    p=ArgumentParser();p.add_argument('sources',nargs='+');p.add_argument('--trials',type=int,default=32)
    p.add_argument('--width',type=int,default=56);p.add_argument('--tag',required=True)
    p.add_argument('--edition',default='experiments.sa_calibration_round7.books_and_gifts')
    args=p.parse_args()
    detours(args.sources,args.trials,import_module(args.edition),args.tag,args.width)
