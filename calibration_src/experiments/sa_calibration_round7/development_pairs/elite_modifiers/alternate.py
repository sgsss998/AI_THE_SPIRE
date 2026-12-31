"""Open the existing card bundle before claiming the relic in the original game."""
import json
from concurrent.futures import ThreadPoolExecutor
from . import original
from ..discovery_mechanics import live
from ... import campaign

def run(index):
    src = original.HERE / f'RETAIL_{index}.json'
    baseline = campaign.read(src)
    cfg = baseline['initial']
    picked = baseline['rows'][2]
    pos = int(picked['sent'].split()[1]) if picked['selected'] != 'bowl' else 0
    def prepare(root, display):
        (root / 'start').write_text(json.dumps(cfg))
        (root / 'plan').write_text(json.dumps(dict(display=display, choices=['card', '@'+str(pos)], floor=baseline['rows'][0]['floor'])))
        return ['-Dspire.r7.inventory=' + str(root / 'start')]
    result = live.run(baseline['seed'], 'before-elite-'+str(index), [original.HERE / 'FixtureInventory.java'], original.HERE / 'peer.py', prepare)
    result.update(source_job=baseline['source_job'], initial=cfg, after_relic_reference=campaign.sha(src))
    path = original.HERE / f'RETAIL_BEFORE_{index}.json'
    campaign.write(path, result)
    print(index, result['rows'][1]['cards'], result['rows'][2]['options'], flush=True)
if __name__ == '__main__':
    import sys
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run, map(int, sys.argv[1:])))
