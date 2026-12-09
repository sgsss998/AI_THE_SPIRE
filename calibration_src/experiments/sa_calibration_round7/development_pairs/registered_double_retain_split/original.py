"""Replay the registered empty selection, then aim the first Strike at each of the four live slots."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.sa_calibration_round7.development_pairs.registered_child_split_lifecycle import original as base
import gzip,json,shutil,sys
HERE=Path(__file__).resolve().parent
def run(slot):
    with TemporaryDirectory() as tmp:
        h=Path(tmp)
        shutil.copyfile(HERE/'CASE_282.json',h/'CASE_282.json')
        (h/'peer.py').write_text((base.source.HERE/'peer.py').read_text().replace('len(actors)!=5','len(actors)!=7'))
        def native(seed,label,classes,driver,prepare):
            def setup(root,display):
                out=prepare(root,display)
                plan=root/'plan';cfg=json.loads(plan.read_bytes())
                if slot>=0:cfg['commands'].append(f'play 1 {slot}')
                plan.write_text(json.dumps(cfg))
                return out
            return base.old.live.run(seed,label+f'-target-{slot}',classes,driver,setup)
        given=SimpleNamespace(**dict(vars(base.old),live=SimpleNamespace(run=native)))
        bind(base.run,source=SimpleNamespace(HERE=h,survey=base.source.survey),old=given)('282-retail')
        path=h/'ORIGINAL_282-retail.json';doc=json.loads(path.read_bytes())
        if slot>=0:doc['inputs']['commands'].append(f'play 1 {slot}')
        name='RETAIL_282' if slot<0 else f'RETAIL_TARGET_{slot}'
        (HERE/f'{name}.json.gz').write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:]) if len(sys.argv)>1 else (-1,0,2,3,6)))
