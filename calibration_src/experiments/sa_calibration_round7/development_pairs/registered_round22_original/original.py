"""Reproduce the 22nd blank-seed original and change one actual input at a time."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json

from ..registered_louse_dagger_turn import native

HERE = Path(__file__).resolve().parent
BRANCHES = dict(fungus=162, fungus_wait=162, fungus_hand_wait=162, fungus_selected_wait=162, slime_target=162, use_potion=233,
                discard_potion=233, replace_forethought=240, undo_forethought=240)


def run(mode):
    prefix = BRANCHES[mode]
    path = HERE / f'ORIGINAL_{mode}.json.gz'
    if path.is_file() and json.loads(gzip.decompress(path.read_bytes()))['status'] == 'settled':
        return
    journal = native.archive(22) / 'ACTIONS.jsonl'
    rows = [json.loads(line) for line in journal.read_bytes().splitlines()][:prefix]
    trace = (native.previous.HERE.parent / 'registered_fungi_wait/Observe.java').read_text()
    trace = trace.replace('AbstractDungeon.floorNum!=7', 'AbstractDungeon.floorNum!=13')
    marker = '||!ms.get(1).id.equals("FungiBeast")||ms.get(1).currentHealth>0'
    assert trace.count(marker) == 1
    trace = trace.replace(marker, '||!ms.get(1).id.equals("SpikeSlime_M")||!Files.isRegularFile(Paths.get(System.getProperty("r7.fungihold")).resolve("armed"))')
    code = Path(native.branch_peer.__file__).read_text()
    signature = code[code.index('def faces(cards):'):code.index('def run(root):')]
    source = (HERE / 'peer.py').read_text().replace('# ORIGINAL_SIGNATURE', signature)
    if mode in ('fungus_hand_wait','fungus_selected_wait'):
        source=source.replace("mode in ('fungus', 'fungus_wait', 'slime_target')","mode.startswith('fungus') or mode=='slime_target'")
        start=source.index("                if screen=='HAND_SELECT' and not sel and states[-1]['command']=='play 3':")
        end=source.index("                    record('confirmed',q)",start)
        source=source[:start]+(HERE/'hold_in_hand.inc').read_text()+source[end:]
    def prepare(root, display):
        (root / 'plan').write_text(json.dumps(dict(prefix=rows, display=display, mode=mode)))
        return ['-Dr7.fungihold=' + str(root)]
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        java = folder / 'Observe.java'
        java.write_text(trace)
        driver = folder / 'peer.py'
        driver.write_text(source)
        result = native.previous.live.run(rows[0]['before']['raw']['game_state']['seed'],
                       'actual22-' + mode, [java], driver, prepare)
        result.update(journal=native.previous.campaign.files.sha(journal), mode=mode,
                      peer=native.previous.campaign.files.sha(driver), observer=native.previous.campaign.files.sha(java))
    dest = path if result.get('status') == 'settled' else path.with_name('ATTEMPT_' + path.name)
    dest.write_bytes(gzip.compress(json.dumps(result).encode(), mtime=0))
    print(mode, result.get('status'), result.get('prefix'), [(z['label'], z.get('command')) for z in result.get('states', [])], flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('branches', nargs='+', choices=BRANCHES)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(run, args.branches))
