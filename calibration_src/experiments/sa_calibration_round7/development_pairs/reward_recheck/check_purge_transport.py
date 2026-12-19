"""Exercise the ordinary collector's A173 command against the installed game and validate its effect."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native import hand_wire, verify_fresh_offline
from . import native_cleric, survey


def revised_copy(source, target):
    if source == survey.HERE / 'cleric_peer.py' and target.name == 'peer.py':
        shutil.copyfile(source, target.with_name('route.py'))
        for name in ('fresh_peer.py', 'hand_wire.py'):
            shutil.copyfile(verify_fresh_offline.HERE / name, target.with_name(name))
        target.with_name('transport.json').write_text(json.dumps(verify_fresh_offline.config()))
        return shutil.copyfile(survey.HERE / 'wire_peer.py', target)
    return shutil.copyfile(source, target)


def save_witness(path, record):
    if path.name != 'CLERIC_ORIGINAL.json' or record['fixture'] or record['status'] != 'settled':
        raise ValueError('Expected a real, completed Cleric interaction')
    original = next(g for g in record['grids'] if 'adapter_receipt' in g)
    before, after = original['adapter_input'], original['adapter_result']
    receipt = hand_wire.purge_cancel_receipt(before, after)
    assert receipt and receipt == original['adapter_receipt']
    assert not hand_wire.purge_cancel_receipt(before, before)
    wrong = deepcopy(after)
    wrong['raw']['game_state']['screen_state']['cards'].reverse()
    assert not hand_wire.purge_cancel_receipt(before, wrong)
    wrong = deepcopy(after)
    wrong['raw']['game_state']['deck'].pop()
    assert not hand_wire.purge_cancel_receipt(before, wrong)
    wrong = dict(after, session='different')
    assert not hand_wire.purge_cancel_receipt(before, wrong)
    result = dict(seed=record['seed'], original_game=record['original'], command='key CANCEL', action=173,
                  policy_sha256=survey.campaign.sha(verify_fresh_offline.HERE/'fresh_peer.py'),
                  adapter_sha256=survey.campaign.sha(verify_fresh_offline.HERE/'hand_wire.py'),
                  original_inputs=len(record['commands'])+len(record['grids'])-1,
                  before=before, after=after, receipt=receipt,
                  final_deck=record['grids'][-1]['deck'], selected=record['selected'], rejected_mutations=4)
    survey.campaign.write(survey.HERE/'PURGE_WIRE.json', result)


def run():
    writer = SimpleNamespace(read=survey.campaign.read, sha=survey.campaign.sha, write=save_witness)
    scope = SimpleNamespace(HERE=survey.HERE, session=survey.session, step=survey.step, campaign=writer)
    bind(native_cleric.run, survey=scope, shutil=SimpleNamespace(copyfile=revised_copy))()


if __name__ == '__main__':
    run()
