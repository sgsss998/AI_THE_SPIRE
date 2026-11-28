"""Cross-check physical attack choices and matched or blocked curses at actual development stops."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from collections import Counter
import json
import sqlite3
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from .. import physical_city_choices as edition
from ..campaign import RUNS,write,sha
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..match_board.observation import faces
from ..match_relics.session import OMAMORI
from experiments.match_play193.session import read_board
from . import session

HERE=Path(__file__).resolve().parent

def routes():
    jobs={}
    for name in ("discovery-300-v38","discovery-strong-1000-v36","discovery-late-10000-v39"):
        with sqlite3.connect(f"file:{RUNS/name/'progress.sqlite3'}?mode=ro",uri=True) as c:
            rows=c.execute("select data from episodes where data like '%unresolved_choice_boundary:SECRET_WEAPON%' or data like '%unresolved_choice_boundary:Env.matchSeen.public_grid%' order by idx limit 60").fetchall()
        for (record,) in rows:
            r=json.loads(record)
            if r["reason"]!="unsupported":continue
            signature=(r["seed"],tuple(r["actions"]))
            jobs[signature]=(r["seed"],r["actions"],r["cause"])
    return list(jobs.values())

def one(item):
    seed,line,cause=item
    e,s,f=to(edition,seed,line)
    if f.page==session.GRID:
        slots=e._r7_skill_grid[2];result=[]
        for j,pos in enumerate(slots):
            e,s,f=to(edition,seed,line);cards=session.skills.previous.cards(e)
            aid=session.choice_action(j)
            assert aid in legal(f)
            g=step(s,f,aid);post=session.skills.previous.cards(e)
            assert post[0]==cards[0]+(cards[2][pos],) and post[2]==cards[2][:pos]+cards[2][pos+1:]
            result.append(dict(action=aid,from_draw=pos,card=cards[2][pos],after=g.page))
        return dict(seed=seed,steps=len(line),page=f.page,branches=result)
    if f.page!="MATCH_INTRO":
        return dict(seed=seed,steps=len(line),page=f.page,remaining=cause)
    twice=line+[110,110]
    e,s,f=to(edition,seed,twice)
    physical=faces(e,f)[::2];pairs=[]
    for i,card in enumerate(physical):
        second=next((j for j,k in enumerate(physical) if k==card and j>i),None)
        if second is None:continue
        e,s,f=to(edition,seed,twice)
        initial=f.state.vector
        off=next((j+1 for j in range(32,112,2) if initial[j]==OMAMORI),None)
        order=[]
        for pos in (i,second):
            m=e._match_game
            bindings=read_board(m.raw,m.attempts).bindings()
            action=next(a for a,eid in bindings.items() if eid==81+pos)
            order.append(action)
            f=step(s,f,action)
        v=f.state.vector
        curse=session.skills.previous.schema()["native_card_types"][str(card-1)]=="CURSE"
        blocked=curse and off is not None and initial[off]>1
        if blocked:
            assert v[22]==initial[22] and v[off]==initial[off]-1 and v[706:898]==initial[706:898]
        else:
            assert v[22]==initial[22]+1 and v[706+int(initial[22])*2]==card
        assert len(legal(f))>=10 and not {i,second}&set(read_board(e._match_game.raw,e._match_game.attempts).selectable)
        pairs.append(dict(card=card,positions=[i,second],actions=order,blocked=blocked))
    return dict(seed=seed,steps=len(line),page="MATCH_BOARD",pairs=pairs)


def original():
    methods=("cards.colorless.SecretWeapon#use","actions.unique.AttackFromDeckToHandAction#update",
             "relics.Omamori#use","relics.OrnamentalFan#onUseCard")
    methods_by_name=dump(methods)
    proof={}
    for name in methods:
        cls,method=name.split("#")
        instructions="\n".join(next(code for key,code in methods_by_name[cls].items() if key.startswith(method+"(")))
        proof[name]=sha256(instructions.encode()).hexdigest()
        if cls.endswith("SecretWeapon"):assert "AttackFromDeckToHandAction" in instructions
        if cls.endswith("FromDeckToHandAction"):assert all(word in instructions for word in ("ATTACK","addToRandomSpot","selectedCards"))
        if cls.endswith("Omamori"):assert "counter" in instructions
    assert sha(JAR)==RETAIL
    return dict(jar=RETAIL,methods=proof)


def main():
    jobs=routes()
    with ProcessPoolExecutor(2) as pool:results=list(pool.map(one,jobs))
    counts=Counter(r["page"] for r in results)
    assert counts[session.GRID] and any(p["blocked"] for r in results for p in r.get("pairs",[]))
    proofs=original()
    write(HERE/"RESULT.json",dict(edition=edition.__name__,routes=results,counts=dict(counts),original=proofs))
    print(counts,flush=True)

if __name__=="__main__":main()
