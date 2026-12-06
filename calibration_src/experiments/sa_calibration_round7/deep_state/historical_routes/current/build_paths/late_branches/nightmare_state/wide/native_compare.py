"""Replay original inputs through S3652, retaining the original adjudication and prior Panache check."""
from contextvars import ContextVar
from importlib import import_module
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....panache.wide import native_compare as prior
from .. import edition
from . import geometry

measured=ContextVar('card_instance_native_measurements',default=None)
NAMES={'RitualDagger','Genetic Algorithm'}
def smoke_frame(f):return prior.smoke_frame(edition.trimmed(f))
wait=bind(prior.old.replay.natural_wait,smoke_frame=smoke_frame)
replay_all=bind(prior.old.replay.retail_replay,geometry=geometry,natural_wait=wait)
def original_action(row,f,e):return prior.original_action(row,edition.trimmed(f),e)
def inspect(f,e,row):return prior.inspect(edition.trimmed(f),e,row)
def decoded(g,f,e):return prior.decoded(g,edition.trimmed(f),e)

def add_measurements(engine,frame,snap,issues):
    g=snap['raw'].get('game_state',{});c=g.get('combat_state');v=frame.state.vector
    result={'noncombat':False,'independent_card_values':0}
    if not c and (not v[7] or frame.done):
        result['noncombat']=True
        if any(v[3446:]):issues['inactive_card_instance_values']={'original':0,'model':sum(bool(n) for n in v[3446:])}
    elif c and v[7] and not frame.done:
        card_ids=engine._source._backend.CARD_IDS
        hand=c['hand'];screen=g.get('screen_state') or {}
        if g.get('screen_type')=='HAND_SELECT' and 'hand' in screen and 'selected' in screen:
            hand=screen['hand']+screen['selected']
        inputs=((hand,'hand',1253,6,3446,10),(c['draw_pile'],'draw',1313,2,3456,64),
                (c['discard_pile'],'discard',1441,2,3520,64),(c['exhaust_pile'],'exhaust',1569,2,3584,64))
        for cards,name,base,stride,start,count in inputs:
            native=sorted((z['id'],int(z['upgrades']),int(z.get('misc',0))) for z in cards if z['id'] in NAMES)
            model=[]
            for j in range(count):
                face=int(v[base+stride*j])
                if face and card_ids[face-1] in NAMES:
                    model.append((card_ids[face-1],int(v[base+stride*j+1]),int(v[start+j])))
            result['independent_card_values']+=len(native)
            if native!=sorted(model):issues['card_instance_'+name]={'original':native,'model':sorted(model)}
    observed=measured.get()
    if observed is not None:observed[(snap['session'],snap['sequence'])]=result

def comparator(sig):
    parent,expected=geometry.registered.get()
    if sig!=expected.metadata():raise ValueError('Unexpected card-instance model signature')
    inner=prior.comparator(parent.interface_signature().metadata())
    def run(e,f,snap):
        issues=dict(inner(e,edition.trimmed(f),snap));add_measurements(e,f,snap,issues)
        return issues
    return run
methods=SimpleNamespace(**dict(vars(prior.methods),original_action=original_action,inspect=inspect,
        decoded=decoded,make_comparator=comparator,wall=SimpleNamespace(retail_replay=replay_all)))
broader=bind(prior.old.original.raw,geometry=geometry,methods=methods)
def raw(folder,name,dev=False,*,sources=()):
    counts={};obs={};t=measured.set(obs);p=prior.measured.set(counts)
    try:
        with geometry.for_runtime(import_module(name)):result=broader(folder,name,dev,sources=sources)
    finally:measured.reset(t);prior.measured.reset(p)
    result['panache_countdown_audit']=dict(states=len(counts),active=sum(a>0 for a,b in counts.values()),mismatches=sum(a!=b for a,b in counts.values()))
    result['card_instance_audit']=dict(states=len(obs),noncombat_zeros=sum(z['noncombat'] for z in obs.values()),
             independent_card_values=sum(z['independent_card_values'] for z in obs.values()))
    return result
review=bind(prior.reviewed.adjudicate,raw_comparator=SimpleNamespace(adjudicate=raw))
adjudicate=bind(prior.retail_names.adjudicate,previous=SimpleNamespace(adjudicate=review))
run=bind(prior.reviewed.run,adjudicate=adjudicate)
