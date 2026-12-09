"""Maintain the original evidence rules with fixed clock, potion and Panache coordinates."""
from contextvars import ContextVar
from importlib import import_module
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.sa_calibration_round7.ordinary_pairs.reward_inventory.map_return.integration import compare as old
from experiments.sa_calibration_round7.development_pairs.v78 import retail_names
from experiments.sa_calibration_round7.native_evidence import compare as reviewed
from . import compose,geometry

measured=ContextVar('panache_original_decisions',default=None)
def smoke_frame(f):
    parent,_=geometry.registered.get()
    with old.geometry.for_runtime(parent):return old.smoke_frame(compose.trimmed(f))

wait=bind(old.replay.natural_wait,smoke_frame=smoke_frame)
replay_all=bind(old.replay.retail_replay,geometry=geometry,natural_wait=wait)

def original_action(row,f,e):
    return old.original_action(row,compose.trimmed(f),e)
def inspect(f,e,row):
    return old.inspect(compose.trimmed(f),e,row)
def decoded(g,f,e):
    native,model=old.methods.decoded(g,compose.trimmed(f),e)
    real=g.get('combat_state',{}).get('player',{}).get('powers',[])
    if any(power['id']=='Panache' for power in real):
        old_powers=model['all_player_powers']
        lookup=next((key for key in old_powers if key.lower()=='panache'),None)
        if lookup is not None:model=dict(model,all_player_powers=dict(old_powers,**{lookup:f.state.vector[3445]}))
    return native,model

def comparator(sig):
    parent,full=geometry.registered.get()
    if sig!=full.metadata():raise ValueError('Unexpected source model for original comparison')
    inner=old.methods.make_comparator(parent.interface_signature().metadata())
    def run(e,f,snap):
        issues=dict(inner(e,compose.trimmed(f),snap))
        g=snap['raw']['game_state']
        c=g.get('combat_state') or {}
        powers=(c.get('player') or {}).get('powers',[])
        count=next((power['amount'] for power in powers if power['id']=='Panache'),0)
        current=f.state.vector[3445]
        seen=measured.get()
        if seen is not None:
            seen[(snap['session'],snap['sequence'])]=(count,current)
        if count!=current:issues['panache_remaining']={'original':count,'model':current}
        return issues
    return run

methods=SimpleNamespace(**dict(vars(old.methods),original_action=original_action,inspect=inspect,decoded=decoded,
                               make_comparator=comparator,wall=SimpleNamespace(retail_replay=replay_all)))
broader=bind(old.original.raw,geometry=geometry,methods=methods)
def raw(folder,edition,dev=False,*,sources=()):
    obs={};token=measured.set(obs)
    try:
        with geometry.for_runtime(import_module(edition)):result=broader(folder,edition,dev,sources=sources)
    finally:measured.reset(token)
    result['panache_countdown_audit']=dict(states=len(obs),active=sum(a>0 for a,b in obs.values()),mismatches=sum(a!=b for a,b in obs.values()))
    return result
review=bind(reviewed.adjudicate,raw_comparator=SimpleNamespace(adjudicate=raw))
adjudicate=bind(retail_names.adjudicate,previous=SimpleNamespace(adjudicate=review))
run=bind(reviewed.run,adjudicate=adjudicate)
