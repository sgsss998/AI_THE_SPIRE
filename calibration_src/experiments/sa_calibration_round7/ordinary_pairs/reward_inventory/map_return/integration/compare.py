"""Keep the v76 original adjudicator and make both the wait clock and the reversible map explicit."""
from argparse import ArgumentParser
from dataclasses import replace
from pathlib import Path
from importlib import import_module
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .....late_shops.courier.training import compare as original,replay_native as replay,receipts as prior_receipts
from .....native_evidence import compare as reviewed
from ..... import retail
from .....deep_state.reptomancer_seven.edition import TAG as ROSTER_TAG
from .....late_shops.courier.training.candidate import TAG as PROCESS_TAG
from .....selection_inventory.smoke_clock.session import TAG as CLOCK_TAG
from .. import session
from . import geometry,edition

def smoke_frame(frame):
    # Present the certified legacy clock decoder with only its own version and original fields.
    parent,wide=geometry.registered()
    if frame.action_version!=wide.action_version or len(frame.state.vector)!=wide.observation_dimension:
        raise ValueError('Unknown physical layout for the smoke clock')
    version=parent.action_version.removesuffix(PROCESS_TAG).removesuffix(ROSTER_TAG)
    if not version.endswith(CLOCK_TAG):raise ValueError('Expected an authenticated clock registration')
    prior=bind(prior_receipts.smoke_frame,geometry=geometry)(frame)
    return replace(prior,action_version=version)

natural_wait=bind(replay.natural_wait,smoke_frame=smoke_frame)
replay_all=bind(replay.retail_replay,geometry=geometry,natural_wait=natural_wait)


def original_action(row,frame,engine):
    g=row['before']['raw']['game_state']
    if frame.state.vector[-6]==1 and g['screen_type']=='MAP' and row['aid']==176 and 'return' in row['before']['raw']['available_commands']:
        return 176,dict(reason='Original map return to retained Cauldron reward')
    if session.installed_reward(engine) is not None and g['screen_type']=='COMBAT_REWARD' and row['aid']==171 and 'proceed' in row['before']['raw']['available_commands']:
        return 171,dict(reason='Original Cauldron proceed opens a reversible map')
    return original.methods.original_action(row,frame,engine)


def inspect(frame,engine,row):
    if frame.state.vector[-6]==1 or session.installed_reward(engine) is not None:
        return bind(retail.inspect,original_action=original_action)(frame,engine,row)
    return original.methods.inspect(frame,engine,row)


methods=SimpleNamespace(**dict(vars(original.methods),original_action=original_action,inspect=inspect,
                               wall=SimpleNamespace(retail_replay=replay_all)))
_raw=bind(original.raw,geometry=geometry,methods=methods)
def raw(folder,edition,dev=False,*,sources=()):
    with geometry.for_runtime(import_module(edition)):
        return _raw(folder,edition,dev,sources=sources)

adjudicate=bind(reviewed.adjudicate,raw_comparator=SimpleNamespace(adjudicate=raw))
run=bind(reviewed.run,adjudicate=adjudicate)
if __name__=='__main__':
    cli=ArgumentParser(description=__doc__);cli.add_argument('original',type=Path);cli.add_argument('output',type=Path)
    cli.add_argument('--edition',default=edition.__name__);args=cli.parse_args();run(args.original,args.edition,args.output)
