"""Replay every flagged event screen and exercise each physical card, optional drop, and campfire return."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.wing_removal_640.session import current_deck, checked_survivors
from silent_env.runtime import StaleFrameError
from .. import card_screen_inventory as edition
from ..campaign import read,sha,write
from ..death_family.verify import to
from ..wall.verify import step,legal

HERE=Path(__file__).resolve().parent

def stale(session,frame,action):
    try:
        step(session,frame,action)
    except StaleFrameError:
        return
    raise AssertionError("A previous card screen or potion input remained reusable")

def locate(row):
    engine,session,frame=to(edition,row["seed"],row["prefix"])
    assert frame.page==row["page"] and frame.policy_mask==frame.supported_actions and not frame.action_gaps
    return engine,session,frame

def settle_serpent(s,f):
    while f.page.startswith("SERPENT_"):
        assert 110 in legal(f)
        f=step(s,f,110)
    assert f.state.vector[6]==5
    return f

def one(row):
    engine,session,f=locate(row)
    record=dict(seed=row["seed"],index=row["index"],page=f.page,legal=legal(f),prefix_steps=len(row["prefix"]))
    v=f.state.vector
    if f.page.startswith("SERPENT_"):
        assert legal(f)==[105,110]
        e2,s2,f2=locate(row)
        expected=settle_serpent(s2,f2)
        next_=step(session,f,105)
        assert next_.page==f.page and legal(next_)==[110] and next_.state.vector[17]==0
        stale(session,f,105)
        actual=settle_serpent(session,next_)
        assert actual.state.vector[:17]==expected.state.vector[:17] and actual.state.vector[18:898]==expected.state.vector[18:898]
        assert current_deck(engine)==current_deck(e2)
        record.update(after_gold=actual.state.vector[2],permanent_cards=len(current_deck(engine)),discard=True)
        return record
    if 105 in legal(f):
        before=current_deck(engine)
        new=step(session,f,105)
        assert f.page==new.page and current_deck(engine)==before and not new.state.vector[17] and new.policy_mask==new.supported_actions
        stale(session,f,105)
        record["discard"]=True
        if new.page=="PERMANENT_UPGRADE_GRID" and 173 in legal(new):
            restored=step(session,new,173)
            assert restored.state.vector[6]==7 and restored.state.vector[17]==0 and current_deck(engine)==before
            record["campfire_return"]=legal(restored)
    if not f.page.endswith("_GRID"):
        return record
    cards=[aid for aid in legal(f) if 110<=aid<172]
    branches=[]
    for aid in cards:
        e,s,g=locate(row)
        if 105 in legal(g):g=step(s,g,105)
        deck=current_deck(e)
        i=int(g.state.vector[2684+aid-110])-203
        pending=step(s,g,aid)
        assert legal(pending)==[172,173] and current_deck(e)==deck
        cancelled=step(s,pending,173)
        assert cancelled.page==g.page and current_deck(e)==deck and legal(cancelled)==legal(g)
        again=step(s,cancelled,aid)
        done=step(s,again,172)
        finished=current_deck(e)
        if g.page=="WING_REMOVE_GRID":checked_survivors(deck,finished,i)
        else:assert finished==deck[:i]+((deck[i][0],deck[i][1]+1,*deck[i][2:]),)+deck[i+1:]
        assert done.state.vector[17:22]==g.state.vector[17:22]
        branches.append(dict(action=aid,slot=i,card=deck[i][0],page=done.page))
    record["physical_branches"]=branches
    return record


def main():
    rows=read(HERE/"SURVEY.json")
    with ProcessPoolExecutor(3) as pool:
        tested=list(pool.map(one,rows))
    assert len(tested)==24 and all(t["legal"] for t in tested)
    result=dict(edition=edition.__name__,source_sha256=sha(HERE/"SURVEY.json"),
        original_grid_sha256=sha(HERE.parent/"grid_controls/ORIGINAL.json"),
        native_serpent_sha256=sha(HERE.parent/"snake_belt/RESULT.json"),cases=tested,
        counts=dict(Counter(r["page"] for r in tested)),drops=sum(bool(r.get("discard")) for r in tested),
        physical_card_branches=sum(len(r.get("physical_branches",())) for r in tested))
    write(HERE/"RESULT.json",result)
    print(len(tested),result["drops"],result["physical_card_branches"],flush=True)

if __name__=="__main__":main()
