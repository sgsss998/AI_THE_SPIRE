import json
from pathlib import Path
import pytest
from experiments.sa_calibration_round7.background_native import hand_wire
ROOT=Path(__file__).resolve().parents[3]
FRESH=ROOT/'experiments/sa_calibration_round6/fresh'


def sample():
    records=[json.loads(s) for s in (FRESH/'ACTIONS.jsonl').read_text().splitlines()]
    proofs=[json.loads(s) for s in (FRESH/'PHYSICAL.jsonl').read_text().splitlines()]
    return [(r,next(p['proof'] for p in proofs if p['index']==r['index'])) for r in records if r.get('wire_type')=='physical_hand_key']


def test_existing_retail_receive_ack_uses_in_process_key_commands():
    verified=[]
    for row,proof in sample():
        key=hand_wire.encode(row['before'],row['aid'],proof)
        assert hand_wire.verified(row['before'],key,row['after'])
        assert not hand_wire.verified(row['before'],key,row['before'])
        verified.append(key.command)
    assert verified==['key CARD_2','key CONFIRM']


def test_distinct_instance_on_same_display_row_is_rejected():
    row,proof=sample()[0]
    with pytest.raises(ValueError):
        hand_wire.encode(row['before'],row['aid'],dict(proof,object_uuid='51df900f-db61-4b34-9461-f84baf50c613'))

def test_shipped_game_renderer_and_private_pointer_on_software_device():
    import sys
    if sys.platform!='darwin':pytest.skip('This backend uses the macOS private CGL context')
    from experiments.sa_calibration_round7.background_native import runtime_probe
    result=runtime_probe.run(4)
    assert result['passed'],result
    assert 'SPRITE_RGB=0,255,0 VIRTUAL_CURSOR=21,9' in result['stdout']


def test_hand_confirm_records_actual_native_destination_without_assuming_discard():
    import copy
    row,proof=sample()[1]
    key=hand_wire.encode(row['before'],row['aid'],proof)
    after=copy.deepcopy(row['after'])
    game=after['raw']['game_state']
    selected=row['before']['raw']['game_state']['screen_state']['selected'][0]['uuid']
    discard=game['combat_state']['discard_pile']
    idx=next(j for j,c in enumerate(discard) if c['uuid']==selected)
    game['combat_state']['draw_pile'].append(discard.pop(idx))
    assert hand_wire.hand_receipt(row['before'],key,after)['observed_destinations'][selected]==['draw_pile']
    assert not hand_wire.verified(row['before'],key,after)


def test_resume_never_dispatches_or_reopens_an_approved_start(tmp_path):
    from experiments.sa_calibration_round7.background_native import collect_fresh as col
    with pytest.raises(ValueError,match='resume never starts'):
        col.watch(tmp_path)
    (tmp_path/'START_INPUT.json').write_text('{}')
    (tmp_path/'RESULT.json').write_text('{"status":"natural_terminal"}')
    assert col.watch(tmp_path)=='natural_terminal'
    assert set(p.name for p in tmp_path.iterdir())=={'START_INPUT.json','RESULT.json'}


def test_blind_scoring_refuses_an_unsealed_original_and_a_historical_run(tmp_path):
    from experiments.sa_calibration_round7.background_native.adjudicate import check_original
    (tmp_path/'START_INPUT.json').write_text('{"development_archive":"r4"}')
    (tmp_path/'RESULT.json').write_text('{"status":"recording"}')
    with pytest.raises(ValueError,match='no natural terminal'):
        check_original(tmp_path)
    (tmp_path/'RESULT.json').write_text('{"status":"natural_terminal"}')
    with pytest.raises(ValueError,match='cannot be mixed'):
        check_original(tmp_path)


def test_unknown_freeze_and_modified_inputs_rejected(tmp_path):
    from experiments.sa_calibration_round7.background_native.adjudicate import validate_freeze
    pin='a'*64;env=dict(entry='dummy',interface={})
    f=tmp_path/'freeze'
    info=dict(edition='dummy',environment=env,suite_sha256=pin,release_commit='1'*40,
              input_hashes={'experiments/sa_calibration_round7/retail.py':pin})
    f.write_text(json.dumps(dict(info,unexpected=True)))
    with pytest.raises(ValueError,match='Unrecognized'):
        validate_freeze(f,check_runtime=False)
    f.write_text(json.dumps(info))
    with pytest.raises(ValueError,match='Frozen input differs'):
        validate_freeze(f,check_runtime=False)


def test_public_bundle_replays_all_120_steps_without_private_paths(tmp_path):
    import tarfile
    from experiments.sa_calibration_round7.background_native import adjudicate as judge
    from experiments.sa_calibration_round7.background_native.offscreen_probe import HERE,digest
    proof=json.loads((HERE/'PORTABLE_R6.json').read_text())
    bundle=HERE/proof['portable_file']
    assert digest(bundle)==proof['portable_sha256']
    with tarfile.open(bundle,'r:gz') as archive:
        archive.extractall(tmp_path,filter='data')
    published=judge.read(tmp_path/'PUBLICATION.json')
    assert all(digest(tmp_path/name)==value for name,value in published['members'].items())
    assert all(b'/Users/' not in p.read_bytes() for p in tmp_path.rglob('*') if p.is_file())
    expected=judge.read(tmp_path/'COMPARISON.json')
    actual=judge.adjudicate(tmp_path,expected['edition'],True)
    assert expected==actual
    assert actual['passing_in_measured_scope']
    assert (actual['original_inputs'],actual['checked_original_inputs'],actual['field_group_checks'])==(120,120,2242)
    assert not actual['first_problem']
