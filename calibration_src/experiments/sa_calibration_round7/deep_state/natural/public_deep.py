"""Single-seed deep exploration. The caller chooses the policy before seeing any game outcomes."""
from argparse import ArgumentParser
from functools import lru_cache
from importlib import import_module
from pathlib import Path

from ...episode import ROOM,option_row
from .run import follow,replay,write

DEFAULT="experiments.sa_calibration_round7.orb_cards"
POLICIES={"supplies":(70,52),"attacks":(110,53),"early_fights":(70,62),"boss_swap":(70,63)}


def choose_rooms(style):
    def choose(frame,legal):
        v=frame.state.vector
        if frame.page=="NEOW_OFFERS":
            # Neow's public row stores the benefit and the drawback, both enum plus one.
            priorities={1:9,2:12,3:4,4:8,5:9,6:5,7:9,8:13,9:7,10:14,11:12,
                        12:8,13:7,14:19,15:20,16:17,17:15,18:12,19:(24 if style=="boss_swap" else 11)}
            penalties={2:0,3:3,4:4,5:8,6:6,7:1}
            offers=[(priorities.get(row[1],0)-penalties.get(row[2],9),-a,a) for a in legal
                    if (row:=option_row(v,a)) and row[0]==9]
            return max(offers)[2] if offers else None
        if v[6]!=5:return None
        buttons=sorted(a for a in legal if 110<=a<117)
        candidates=[int(v[323+6*x]) for x in range(7) if v[322+6*x]==7 and v[327+6*x]]
        if len(buttons)!=len(candidates) or not buttons:return None
        hp=v[0]/max(1,v[1]);act=int(v[4])
        weights={'MONSTER':5 if act==1 else -7,'ELITE':-8 if hp>.78 and act==1 else -55,
                 'EVENT':2 if act==1 else 5,'SHOP':13 if v[2]>=145 else .5,
                 'TREASURE':14,'REST':15 if hp<.65 else 5}
        @lru_cache(None)
        def route(x,y):
            if not (0<=x<7 and 0<=y<15):return 0.
            pos=112+2*(7*y+x);room=ROOM.get(int(v[pos]));edges=int(v[pos+1])
            reward=weights.get(room,0)
            if act==1 and y<5 and room=='MONSTER':reward+=4
            return reward+.84*max((route(x+d-1,y+1) for d in range(3) if edges&(1<<d)),default=0.)
        y=int(v[11])+1
        return max((route(x,y),-a,a) for x,a in zip(candidates,buttons))[2]
    return choose


def game(seed,policy="supplies",edition=DEFAULT,cap=1800,verify=True):
    width,flavor=POLICIES[policy]
    runtime=import_module(edition) if isinstance(edition,str) else edition
    record=follow(seed,-width,0,cap=cap,flavor=flavor,edition=runtime,explicit_actions=[],opening_record={"receipts":[]},
                  defensive=True,commit_choices=True,boss_style=6,planned_rooms=choose_rooms(policy) if flavor>=60 else None)
    record["policy"]=policy
    record["source"]="Normal Silent A20, final act enabled, zero existing actions or seed-specific advice."
    if verify:record["independent_replay"]=replay(record)
    return record


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("seed",type=int);cli.add_argument("--policy",choices=POLICIES,default="supplies")
    cli.add_argument("--edition",default=DEFAULT);cli.add_argument("--out",type=Path)
    args=cli.parse_args();record=game(args.seed,args.policy,args.edition)
    if args.out:write(args.out,record)
    print(record["seed"],record["policy"],record["peak"],record["reason"],len(record["actions"]),record["seconds"])
