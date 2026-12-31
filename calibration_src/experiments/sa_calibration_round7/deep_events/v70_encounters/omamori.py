"""Resolve two physical transformations when exactly one eligible curse is Normality and Omamori is charged."""
from dataclasses import replace
from pathlib import Path
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..augmenter import session as old
from ...event_results.session import relics,OMAMORI
CURSES=tuple(json.loads(Path(old.__file__).with_name('POOLS.json').read_bytes())['curse'])
inspect_rows=bind(old.inspect,GREEN=old.GREEN|{'Normality'})
def inspect(e,offer,base,deck,rng):
    names=e._source._backend.CARD_IDS;normal=sum(names[c[0]-1]=='Normality' for c in deck)
    if normal==0:return old.inspect(e,offer,base,deck,rng)
    if normal!=1 or dict(relics(offer.state.vector)).get(OMAMORI,0)<2:return None
    return inspect_rows(e,offer,base,deck,rng)

def generated(faces,stream):
    rng=old.Sequence(stream);out=[]
    for source in faces:
        pool=CURSES if source=='Normality' else old.POOL
        candidates=[v for v in pool if v!=source];out.append(candidates[rng.integer(len(candidates))])
    return tuple(out),rng.state()

def commit(e,p,second):
    selected=(p.first,second);env=e._source._env;names=e._source._backend.CARD_IDS
    originals=[names[p.cards[i][0]-1] for i in selected]
    if 'Normality' not in originals:return old.commit(e,p,second)
    v=p.base.state.vector
    old.require(dict(relics(v)).get(OMAMORI,0)>=2 and originals.count('Normality')==1,'Missing charm charge for transformed curse')
    faces,rng=generated(originals,p.rng);raw=p.raw;e._current=None
    for k,pos in enumerate(selected):
        live=old.witness().describe(env)
        old.require(live['active'] and (live['task'],live['required'],live['selected'],live['steps'])==(1,2,k,p.raw.engine_steps+k),'Different two-card transform screen')
        ix=[j for j,(wire,up,idx) in enumerate(live['rows']) if idx==pos and (wire+1,int(up))==p.cards[pos][:2]]
        old.require(len(ix)==1 and env.is_valid(81+ix[0]) and env.step(81+ix[0]) and env.steps==raw.engine_steps+1,'Unbound transform target')
        raw,post=e._refresh(raw,81+ix[0])
        if k==0:old.require(old.current_deck(e)==p.cards and old.reader().streams(env)[1]==p.rng,'First choice changed the deck')
    w=post.state.vector;deck=old.current_deck(e);survivors=tuple(c for i,c in enumerate(p.cards) if i not in selected)
    want_relics=tuple((r,n-int(r==OMAMORI)) for r,n in relics(v))
    old.require(post.page=='DELEGATED' and w[6]==5 and w[:6]==v[:6] and w[16:22]==v[16:22] and w[22]+1==v[22]
                and relics(w)==want_relics and deck[:-1]==survivors and deck[-1][1:]==(0,0,False)
                and names[deck[-1][0]-1]==faces[1-originals.index('Normality')] and old.reader().streams(env)[1]==rng
                and old.deck(w)==tuple(c[:2] for c in deck),'Incorrect Omamori transformation receipt')
    # The result screen otherwise retains the charm counter from before the two picks.
    settled=list(p.offer.state.vector);settled[32:112]=w[32:112]
    event_offer=replace(p.offer,state=replace(p.offer.state,vector=tuple(settled)))
    e._augmenter=None;e._r7_picker=old.Picker(1,'AUGMENTER',event_offer,p.base,p.raw,p.cards,p.positions,(),mapped=post,final_raw=raw)
    return e._r7_grid_result(e._r7_picker)
