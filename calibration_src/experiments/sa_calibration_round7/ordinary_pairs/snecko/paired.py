from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json
from ... import physical_cards_and_bronze as base,campaign
from ...wall.verify import legal,step
from ...combat_edges.last_stops.choices.session import cards
from . import session,candidate
HERE=session.HERE
@lru_cache
def fixture():
    with TemporaryDirectory() as t:return session.belt.build(t,HERE/'fixture.cpp','_r7_seed15_oil_fixture')
def position(ordinary,module):
    path=HERE.parents[3]/'native_runtime/compact_fixture_hand_potion193_seed15/hand_audit/commands.jsonl';n=50 if ordinary else 60
    with path.open() as rows:
        actions=[json.loads(l)['aid'] for l in rows][:n]
    e=module.make_engine();s=module.make_session(e);f=s.reset(15)
    for a in actions[:-1]:f=step(s,f,a)
    src=e._source;prior=src._capture;k=fixture()
    def captured():
        (k.ordinary if ordinary else k.fork)(src._env)
        return prior()
    src._capture=captured
    try:f=step(s,f,actions[-1])
    finally:src._capture=prior
    return e,s,f
def scenario(ordinary,ed,*,throw=False):
    e,s,f=position(ordinary,ed);env=e._source._env;names=e._source._backend.CARD_IDS
    src=campaign.read(HERE/('ORIGINAL_ORDINARY.json' if ordinary else 'ORIGINAL.json'));suffix='_ORDINARY' if ordinary else ''
    with gzip.open(HERE/('ORIGINAL_EVENTS'+suffix+'.jsonl.gz'),'rt') as p:events=[json.loads(l) for l in p]
    rights=legal(f);assert 105 in rights and (70 in rights or throw)
    old=cards(e);rng=session.observer().rng(env)
    f=step(s,f,105 if throw else 70)
    if throw:
        assert cards(e)==old and session.observer().rng(env)==rng and not any(session.observer().queue(env))
        return dict(discard=True,legal=rights,costs_unmodified=True)
    if not ordinary:
        q=[v for v in f.state.vector[session.START:session.START+50] if v]
        assert q==[session.DRAW,session.COST] and cards(e)==old and session.observer().rng(env)==rng
        assert any(r['pending'][-2:]==['DrawCardAction','RandomizeHandCostAction'] and r['screen']=='HAND_SELECT' for r in events)
        f=step(s,f,172)
    last=events[-1];model=cards(e);hand=[(names[c[0]-1],c[3],c[4]) for c in model[0]]
    original=[(face,int(cost),int(turn)) for face,uuid,cost,turn in last['hand']]
    normalized=[(face,-3,-3) if (face,cost,turn)==('AscendersBane',-2,-2) else (face,cost,turn) for face,cost,turn in original]
    raw=tuple(int(last[k]) for k in ('seed0','seed1','calls'))
    assert session.observer().rng(env)==raw and len(hand)==len(normalized) and [x[0] for x in hand]==[x[0] for x in normalized]
    diffs=[(idx,x,y) for idx,(x,y) in enumerate(zip(hand,normalized)) if x!=y]
    piles={}
    for label,pile in [('discard',model[1]),('draw',model[2])]:
        actual=[(names[c[0]-1],c[3],c[4]) for c in pile]
        want=[(face,base,turn) for face,_,base,turn in last[label]]
        want=[(face,-3,-3) if (face,base,turn)==('AscendersBane',-2,-2) else (face,base,turn) for face,base,turn in want]
        assert actual==want,(ordinary,label,actual,want)
        piles[label]=actual
    assert f.state.vector[0]==src['potion'][-1]['state']['hp'] and not any(f.state.vector[17:22])
    return dict(type='ordinary' if ordinary else 'during_hand',allowed=rights,public_after=legal(f),physical_hand=hand,original=original,final_rng=raw,
                other_piles=piles,changes=diffs,queued=None if ordinary else q)
def run():
    ed=candidate.wrap(base);held=scenario(False,ed);normal=scenario(True,ed);old=scenario(True,base);drop=scenario(False,ed,throw=True)
    assert not held['changes'] and not normal['changes'] and len(old['changes'])==1 and old['changes'][0][0]==2
    campaign.write(HERE/'PAIRED.json',dict(seed=15,held=held,ordinary=normal,obsolete_ordinary=old,discard=drop))
    print(normal['physical_hand'][2],old['physical_hand'][2],held['final_rng'],flush=True)
if __name__=='__main__':run()
