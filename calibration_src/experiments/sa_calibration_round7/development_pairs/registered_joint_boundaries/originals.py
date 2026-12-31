"""Compare blank-seed original runs against the combined public game interface."""
import argparse
import gzip
import json
from dataclasses import replace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_dagger_roster.roster import active
from ..retail_convergence_random_originals import compare as previous
from . import campaign,edition,policy_geometry as geometry

def registered():
    sig=edition.interface_signature()
    parent=edition.sentries.calibrated.interface_signature()
    if (sig.observation_dimension,sig.actions,parent.observation_dimension,parent.actions)!=(3657,224,3652,224):
        raise ValueError('Unexpected original comparator layout')
    return sig,parent

def base(frame):
    sig,parent=registered()
    if (frame.state.state_version!=sig.state_version or frame.action_version!=sig.action_version or
            len(frame.state.vector)!=3657 or len(frame.supported_actions)!=224):
        raise ValueError('Unregistered frame in original-game comparison')
    if active(getattr(frame,'snake_roster',None)):
        raise ValueError('Direct roster-to-original coordinate comparison required on this decision')
    return replace(frame,action_version=parent.action_version,
                   state=replace(frame.state,vector=frame.state.vector[:3652],state_version=parent.state_version))

build=bind(previous.build,registered=registered,geometry=geometry,base=base)
compare=bind(previous.run,registered=registered,edition=edition,geometry=geometry,build=build)

def run(number):
    folder=campaign.files.HERE/'background_native'/'development'/f'random{number:02}'/'recording'
    native=campaign.files.read(folder/'RESULT.json')
    initial=campaign.files.read(folder/'START_INPUT.json')
    autosave=campaign.files.read(folder/'AUTOSAVE_SEED.json')
    if initial['seed_argument'] is not None or autosave['seed_set'] or native['terminal']['raw']['game_state']['screen_type']!='GAME_OVER':
        raise ValueError('Expected a naturally ended game generated from a blank original seed')
    report=compare(folder,number)
    body=json.dumps(report,ensure_ascii=False,separators=(',',':')).encode()
    dest=campaign.HERE/'originals';dest.mkdir(exist_ok=True)
    full=dest/f'{number:02}.json.gz';full.write_bytes(gzip.compress(body,mtime=0))
    summary={k:report[k] for k in ('seed','original_inputs','checked_original_inputs','field_group_checks',
                    'first_problem','passing_in_measured_scope','timer_mismatches','terminal_pairs','last_decision_pair')}
    summary.update(version=edition.interface_signature().state_sha256,seed_set=autosave['seed_set'],
                   terminal=native['terminal']['raw']['game_state']['screen_state'],
                   source_sha256=campaign.files.sha(folder/'ACTIONS.jsonl'),full_sha256=campaign.files.sha(full))
    campaign.files.write(dest/f'{number:02}.json',summary)
    print(number,summary['seed'],summary['checked_original_inputs'],summary['first_problem'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('game',type=int,nargs='+')
    for n in p.parse_args().game:run(n)
