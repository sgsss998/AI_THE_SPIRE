"""Resolve actual duplicate shelf items, combat card offers and the signed Wraith Form power."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import compare as old,paired
from ..late_shops.duplicate_potions.adapter import bind as shop_item
from ..seven_runner import geometry
from ..native_evidence import compare as facts

def original_action(row,frame,engine):
    merchandise=shop_item(row,frame,engine)
    if merchandise is not None:return merchandise
    return old.original_action(row,frame,engine)

def inspect(frame,engine,row):
    if row['before']['raw']['game_state']['screen_type']=='SHOP_SCREEN':
        return bind(old.prior.previous.inspect,original_action=original_action)(frame,engine,row)
    return old.inspect(frame,engine,row)

def signed_powers(game,model):
    powers=game['combat_state']['player']['powers']
    converted=dict(model)
    for p in powers:
        if (p['id'],p['name'])==('Wraith Form v2','Wraith Form') and 'wraithform' in converted:
            converted['wraithformv2']=-converted.pop('wraithform')
        elif (p['id'],p['name'])==('IntangiblePlayer','Intangible') and 'intangible' in converted:
            converted['intangibleplayer']=converted.pop('intangible')
    return converted

def decoded(game,frame,engine):
    native,model=old.prior.decoded(game,frame,engine)
    return native,dict(model,all_player_powers=signed_powers(game,model['all_player_powers']))

def raw(folder,edition,dev=False):
    sig=import_module(edition).interface_signature()
    methods=SimpleNamespace(make_comparator=old.make_comparator,original_action=original_action,inspect=inspect,
        coordinates=old.prior.coordinates,actual_seven=old.prior.actual_seven,decoded=decoded,wall=old.prior.wall)
    with geometry.using(sig):return paired.run(folder,edition,dev,methods)
adjudicate=bind(facts.adjudicate,raw_comparator=SimpleNamespace(adjudicate=raw))
run=bind(facts.run,adjudicate=adjudicate)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('edition');p.add_argument('destination',type=Path)
    a=p.parse_args();run(a.folder,a.edition,a.destination)
