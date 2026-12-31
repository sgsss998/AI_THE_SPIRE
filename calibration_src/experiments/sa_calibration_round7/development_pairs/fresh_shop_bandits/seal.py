"""Require a game-generated unused seed and a real terminal recording, then verify each exported record."""
import gzip
import hashlib
import json
import tarfile
from .run import HERE,campaign,development_start,edition,digest
from ...background_native import archive

def seal(name):
    folder=development_start.HERE/'development'/name;recording=folder/'recording'
    reservation=campaign.read(recording/'START_INPUT.json')
    original=campaign.read(recording/'RESULT.json')
    auto=campaign.read(recording/'AUTOSAVE_SEED.json')
    game=original['terminal']['raw']['game_state']
    report=campaign.read(recording/'COMPARISON.json')
    assert reservation['seed_argument'] is None and original['status']=='natural_terminal' and auto['seed_set'] is False
    seed=auto['seed']%(1<<64)
    assert seed==report['seed']==game['seed']%(1<<64) and seed not in campaign.read(folder/'prior-seeds.json')
    assert report['edition']==edition.__name__ and report['signature']['state_sha256']==edition.interface_signature().state_sha256
    assert report['journal_sha256']==original['trace_sha256']==digest(recording/'ACTIONS.jsonl')
    rows=campaign.read(folder/'REPORT.json')
    assert rows['native_steps']==report['original_inputs'] and len(report['rows'])<=rows['native_steps']
    local=folder/'local.tar.gz';portable=folder/(name+'-portable.tar.gz')
    archive.pack(recording,local)
    manifest=archive.portable_copy(local,portable)
    with tarfile.open(portable,'r:gz') as bag:
        for n,h in manifest['members'].items():
            assert hashlib.sha256(bag.extractfile(n).read()).hexdigest()==h
    campaign.write(folder/'PUBLICATION.json',manifest)
    result=dict(purpose='development only',seed=seed,game_generated=True,version=reservation['original_game'],
        model=edition.interface_signature().state_sha256,original_commands=report['original_inputs'],
        executed=report['checked_original_inputs'],floor=game['floor'],hp=game['current_hp'],gold=game['gold'],
        agreement=report['passing_in_measured_scope'],field_groups=report['field_group_checks'],
        natural_replay=report['naturally_replayed'],first=report['first_problem'],situations=report['mechanisms'],
        archive=portable.name,archive_sha256=digest(portable))
    campaign.write(HERE/(name.upper()+'.json'),result)
    print({k:v for k,v in result.items() if k not in ('situations','first')},'first',str(result['first'])[:300],flush=True)
if __name__=='__main__':
    import sys
    seal(sys.argv[1])
