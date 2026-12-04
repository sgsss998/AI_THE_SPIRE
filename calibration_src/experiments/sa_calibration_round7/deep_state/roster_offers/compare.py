"""Keep signed shop objects, actual nested offers, negative Wraith Form power and original monster slots."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...original_offers import compare as offers,paired,resolved
from ...native_evidence import compare as reviewed
from ..reptomancer_runner import geometry,native_retail as roster

def original_action(row,frame,engine):
    found=resolved.shop_item(row,frame,engine)
    if found is not None:return found
    verified=offers.binding(row,frame,engine,offers.view.NATIVE)
    if verified and row['aid'] in verified[0]:return row['aid'],verified[0][row['aid']]
    return roster.original_action(row,frame,engine)

def inspect(frame,engine,row):
    game=row['before']['raw']['game_state']
    if game['screen_type']=='SHOP_SCREEN' or offers.binding(row,frame,engine,offers.view.NATIVE):
        return bind(offers.prior.previous.inspect,original_action=original_action)(frame,engine,row)
    return roster.inspect(frame,engine,row)

def decoded(game,frame,engine):
    native,model=roster.decoded(game,frame,engine)
    return native,dict(model,all_player_powers=resolved.signed_powers(game,model['all_player_powers']))

make_comparator=bind(offers.make_comparator,prior=roster)
methods=SimpleNamespace(original_action=original_action,inspect=inspect,decoded=decoded,make_comparator=make_comparator,
                        coordinates=roster.coordinates,actual_seven=roster.actual_seven,wall=roster.wall)

def raw(folder,edition,dev=False):
    sig=import_module(edition).interface_signature()
    with geometry.using(sig):return paired.run(folder,edition,dev,methods)

adjudicate=bind(reviewed.adjudicate,raw_comparator=SimpleNamespace(adjudicate=raw))
run=bind(reviewed.run,adjudicate=adjudicate)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('edition');p.add_argument('destination',type=Path)
    a=p.parse_args();run(a.folder,a.edition,a.destination)
