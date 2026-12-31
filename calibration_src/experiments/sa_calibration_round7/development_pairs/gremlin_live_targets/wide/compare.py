"""The full v82 original comparator with explicit Gremlin target mapping and all inherited measurements."""
from contextvars import ContextVar
from types import SimpleNamespace
from importlib import import_module
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....deep_state.historical_routes.current.build_paths.panache.wide import native_compare as parent
from ....original_offers import paired
from . import controls,physical

current=ContextVar('gremlin_decoded_original',default=None)
def decoded(game,f,e):
    current.set(None)
    if not physical.many(game):return parent.decoded(game,f,e)
    try:indices=physical.positions(game,f,e)
    except physical.RosterError as exc:
        current.set((game,None))
        count=len(game['combat_state']['monsters'])
        return {'incoming':['unbound original roster',count]},{'incoming':['unresolved model binding',str(exc)]}
    reduced=physical.folded(game,indices);current.set((game,reduced))
    return parent.decoded(reduced,f,e)

def canonical(game,data):
    pair=current.get();current.set(None)
    if pair and pair[0] is game and pair[1] is None:return data
    return paired.canonical_power_names(pair[1] if pair and pair[0] is game else game,data)

def comparator(sig):
    previous=parent.comparator(sig)
    def compare(e,f,snap):
        raw=snap['raw'];g=raw['game_state']
        if not physical.many(g):return previous(e,f,snap)
        try:indices=physical.positions(g,f,e)
        except physical.RosterError as exc:return {'gremlin_physical_roster':dict(original=str(exc),model='unbound')}
        # The original packet and callbacks remain intact in the archive. Keep every currently occupied actor,
        # including a newly killed actor awaiting replacement, and all non-actor fields.
        reduced=physical.folded(g,indices)
        issues=previous(e,f,dict(snap,raw=dict(raw,game_state=reduced)))
        actors=physical.enemy_rows(g,f,e)
        if not actors['matched']:issues['gremlin_physical_roster']=actors
        return issues
    return compare

def measured_fight(g):
    return physical.many(g) or parent.methods.actual_seven(g)

methods=SimpleNamespace(**dict(vars(parent.methods),coordinates=SimpleNamespace(parse_command=physical.parsed),
    actual_seven=measured_fight,decoded=decoded,make_comparator=comparator,original_action=controls.original_action,
    inspect=controls.inspect,model_to_original=controls.model_to_original))
paired_run=bind(paired.run,canonical_power_names=canonical)
broader=bind(parent.old.original.raw,geometry=parent.geometry,methods=methods,paired=SimpleNamespace(run=paired_run))
raw=bind(parent.raw,broader=broader)
review=bind(parent.reviewed.adjudicate,raw_comparator=SimpleNamespace(adjudicate=raw))
adjudicate=bind(parent.retail_names.adjudicate,previous=SimpleNamespace(adjudicate=review))
run=bind(parent.reviewed.run,adjudicate=adjudicate)
