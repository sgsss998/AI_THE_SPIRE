"""Repeat the same physical Mirror choice with the game's own visual-effects setting."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip
import json

from ..registered_shop_acquisitions import mirror_trace, original
from ..registered_remaining_shops import source as positions

HERE = Path(__file__).resolve().parent
CASES = {4101: 0, 4398: 1, 4948: 0, 5748: 2}
DISABLED = 'com.megacrit.cardcrawl.core.Settings.DISABLE_EFFECTS'
FAST = 'com.megacrit.cardcrawl.core.Settings.FAST_MODE'


def run(case, *, selection=None, words=mirror_trace.WORDS, folder=HERE, allow_upgrade=False, continuous=False):
    index, disabled, repeat = case
    pick = CASES[index] if selection is None else selection
    output = folder / f'TRACE_{index}_{pick}_{int(disabled)}_{repeat}.json.gz'
    if output.exists():
        data = json.loads(gzip.decompress(output.read_bytes()))
        assert data['mirror']['disabled_effects'] is disabled and data['status'] == 'settled'
        assert data['purchase' if continuous else 'mirror']['before'] == list(map(str, words))
        return
    with TemporaryDirectory() as temp:
        work = Path(temp)
        # The registered shop generator, player inventory and floor are held fixed.
        shop = original.source
        setup = original.bind(shop.setup, HERE=positions.HERE)
        def live(seed, label, java, peer, prepare):
            if not (allow_upgrade or continuous):
                return shop.live.run(seed, label, java, peer, prepare)
            # The collecting peer normally expects identical upgrades. Molten Egg may upgrade the copy.
            # The ordered deck, physical UUID and both upgrade counts are still in the original receipt.
            match = "c[1]==selected['upgrades']"
            text = peer.read_text()
            if allow_upgrade:
                assert text.count(match) == 1
                text=text.replace(match, "c[1] in (selected['upgrades'],selected['upgrades']+1)")
            if continuous:
                prior=prepare
                def prepare(root,display):
                    return [*prior(root,display),'-Dr7.relicWords='+','.join(map(str,words)),
                            '-Dr7.relicJournal='+str(root/'purchase')]
                marker="out['mirror']=json.loads((root/'mirror-process').read_bytes())"
                assert text.count(marker)==1
                text=text.replace(marker,marker+";out['purchase']=json.loads((root/'purchase').read_bytes())")
                java=[*java,original.HERE/'RelicProcess.java']
            with TemporaryDirectory() as temp_peer:
                driver = Path(temp_peer) / 'peer.py'
                driver.write_text(text)
                return shop.live.run(seed, label, java, driver, prepare)
        source = SimpleNamespace(**dict(vars(shop), setup=setup, run=original.bind(shop.run, setup=setup),
                                        live=SimpleNamespace(run=live)))
        java = (original.HERE / 'MirrorProcess.java').read_text()
        marker = '    static JsonObject record;'
        add = ('    @SpirePatch(clz=com.megacrit.cardcrawl.core.CardCrawlGame.class,method="render")\n'
               '    public static class VisualMode {\n'
               '        public static void Prefix(){' + DISABLED + '=' + str(disabled).lower() + ';}\n'
               '    }\n')
        assert java.count(marker) == 1 and java.count('record.add("before",words());') == 1
        java = java.replace(marker, add + marker).replace('record.add("before",words());',
                    'record.add("before",words());record.addProperty("disabled_effects",' + DISABLED +
                    ');record.addProperty("fast_mode",' + FAST + ');')
        if continuous:
            reset='((RandomXS128)MathUtils.random).setState(Long.parseUnsignedLong(seed[0]),Long.parseUnsignedLong(seed[1]));'
            assert java.count(reset)==1
            java=java.replace(reset,'/* The registered stream continues from actual payment. */')
        (work / 'MirrorProcess.java').write_text(java)
        (work / 'MirrorTrace.inc').write_bytes((original.HERE / 'MirrorTrace.inc').read_bytes())
        proxy = SimpleNamespace(**dict(vars(original), HERE=work, source=source))
        original.bind(mirror_trace.run, original=proxy, WORDS=words)((index, pick, repeat))
        raw = (work / f'MIRROR_TRACE_{index}_{pick}_{repeat}.json.gz').read_bytes()
        data = json.loads(gzip.decompress(raw))
        assert data['status'] == 'settled' and data['mirror']['disabled_effects'] is disabled
        assert data['purchase' if continuous else 'mirror']['before'] == list(map(str, words))
        assert data['position'] == shop.files.sha(positions.HERE / f'POSITION_{index}.json')
        pending = output.with_suffix('.part')
        pending.write_bytes(raw)
        pending.replace(output)
        print(index, disabled, repeat, data['mirror']['gain_frame'], len(data['mirror']['stack_trace']), flush=True)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--workers', type=int, default=2)
    cli.add_argument('--indices', nargs='+', type=int, choices=CASES, default=list(CASES))
    cli.add_argument('--repeats', type=int, default=2)
    opts = cli.parse_args()
    cases = [(index, disabled, repeat) for repeat in range(1, opts.repeats + 1)
             for disabled in (True, False) for index in opts.indices]
    with ThreadPoolExecutor(opts.workers) as pool:
        list(pool.map(run, cases))
