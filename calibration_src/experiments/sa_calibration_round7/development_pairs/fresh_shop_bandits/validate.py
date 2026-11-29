"""Check the 10-game totals and the first differing actual original frame without loading either game."""
import gzip
import hashlib
import json
import tarfile
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

def validate_run(here,bundle):
    nine=read(here.parent/'combined_shop_bandits/NINE_ORIGINALS.json')
    tenth=read(here/'RANDOM10.json')
    assert nine['signature']==tenth['model']
    assert hashlib.sha256(bundle.read_bytes()).hexdigest()==tenth['archive_sha256']
    with tarfile.open(bundle,'r:gz') as source:
        proof=json.load(source.extractfile('PUBLICATION.json'))
        for name,h in proof['members'].items():
            assert hashlib.sha256(source.extractfile(name).read()).hexdigest()==h
        start=json.load(source.extractfile('START_INPUT.json'))
        auto=json.load(source.extractfile('AUTOSAVE_SEED.json'))
        log=[json.loads(line) for line in source.extractfile('ACTIONS.jsonl')]
        report=json.load(source.extractfile('COMPARISON.json'))
        terminal=json.load(source.extractfile('RESULT.json'))
        wires=[json.loads(line)['command'] for line in source.extractfile('wire.jsonl')]
    assert [c for c in wires if c.startswith('start')]==['start THE_SILENT 20']
    assert auto['seed_set'] is False and start['seed_argument'] is None
    assert tenth['seed']==auto['seed']==report['seed'] and tenth['seed'] not in {g['seed'] for g in nine['games']}
    game=terminal['terminal']['raw']['game_state']
    assert terminal['status']=='natural_terminal' and (game['floor'],game['current_hp'],game['gold'])==(6,0,85)
    assert len(log)==tenth['original_commands']==tenth['executed']==len(report['rows'])==117
    assert tenth['natural_replay'] and report['naturally_replayed']
    assert len(report['unbound_or_different'])==1
    diff=report['unbound_or_different'][0]
    assert diff==tenth['first'] and (diff['index'],diff['phase'])==(117,'after')
    assert set(diff['fields'])=={'incoming','enemy_intents','corpse_powers'}
    assert all(r['status'] in ('presentation_ack','executed') for r in report['rows'])
    assert nine['original_inputs']+tenth['executed']==2117 and nine['field_groups']+tenth['field_groups']==39267
    assert nine['natural']+1==10 and nine['fully_matched']+int(tenth['agreement'])==8
    return log,tenth

def validate(here,bundle):
    log,tenth=validate_run(here,bundle)
    target=read(here/'TARGET_RESULTS.json')
    assert target['edition']==tenth['model']
    for i,branch in enumerate(target['branches']):
        proof=read(here/f'POISON_{i}.json')
        data=(here/proof['archive']).read_bytes()
        assert hashlib.sha256(data).hexdigest()==proof['archive_sha256']
        actual=[json.loads(x) for x in gzip.decompress(data).splitlines()]
        assert branch['target']==proof['target']==i and actual[89]['command']==f'potion use 1 {i}'
        assert [r['command'] for r in actual[:89]]==[r['command'] for r in log[:89]]
        assert branch['matched']==(len(branch['frames'])==4 and all(s['model']==s['original'] for s in branch['frames']))
    print('10 same endings; 8 full checks; 2117 original inputs; first mismatch in game 10 comes after death',flush=True)
if __name__=='__main__':
    import sys
    validate(Path(sys.argv[1]),Path(sys.argv[2]))
