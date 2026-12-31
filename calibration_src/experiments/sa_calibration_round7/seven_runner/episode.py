"""Shared S/A-width-aware selector and endpoint, without changing any existing signed runner."""
from collections import Counter
from functools import lru_cache
from types import SimpleNamespace
from numbers import Integral
from experiments.episode_outcomes193 import rollout
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import episode as old,campaign_choices
from ..double_split import session,coordinates
from ..double_split.audit import parent_action

from . import geometry

def wide(module):return geometry.describe(geometry.signature(module)).actions>193

@lru_cache(maxsize=16)
def classifier(width,version):return bind(rollout.endpoint,ACTION_COUNT=width,POLICY_VERSION=version)

def endpoint(frame,core,*,cap_reached):
    shape=geometry.current()
    return classifier(shape.actions,shape.version)(frame,core,cap_reached=cap_reached)

def option_row(values,action):
    if not isinstance(action,bool) and isinstance(action,Integral) and 193<=action<geometry.current().actions:return ()
    return old.option_row(values,action)

def choose(actions,rng):
    if not any(a>=193 for a in actions):return old.choose(actions,rng)
    cards=[a for a in actions if a<60 or 193<=a<213]
    return rng.choice(cards or [a for a in actions if a not in range(105,110)] or actions)

def score(v,a):
    if a>=223:return 0
    if v[1770]!=7:return old.survival_score(v,a)
    # The old scorer uses actual HP, block, incoming damage and hand position.
    # Reindex all four actual children for scoring; execute the selected public ID unchanged.
    at=geometry.current().extra_at
    visible=[v[993+52*i:1045+52*i] for i in (0,2,3)]+[v[at+52:at+104]]
    folded=list(v);folded[993:1253]=[x for z in visible for x in z]+[0]*52
    addr=coordinates.decode(a)
    if addr is not None:
        slot=session.ORDER[addr.target]
        if slot<0:raise ValueError('Scoring a dead target')
        a=coordinates.encode(addr.kind,addr.item,slot)
    return old.survival_score(folded,a)
standard=bind(old.select,choose=choose,option_row=option_row,survival_score=score)
def select(frame,actions,rng,strategy,visits):
    if strategy!='explore' or frame.state.vector[1770]!=7:return standard(frame,actions,rng,strategy,visits)
    v=frame.state.vector;seen={}
    for a in actions:
        addr=coordinates.decode(a)
        card=addr.item if addr and addr.kind=='play' else a if a<10 else None
        identity=int(v[1253+6*card]) if card is not None else None
        seen[a]=(frame.page,int(v[6]),a,identity)
    low=min(visits[k] for k in seen.values())
    chosen=rng.choice([a for a in actions if visits[seen[a]]==low]);visits[seen[chosen]]+=1
    return chosen
selection=bind(campaign_choices.select,episode=SimpleNamespace(select=select))
run=bind(old._run,endpoint=endpoint,select=selection)
# Other policy implementations replace select() after building this facade.
proxy=SimpleNamespace(_run=run,trial=old.trial,fingerprint=old.fingerprint)
