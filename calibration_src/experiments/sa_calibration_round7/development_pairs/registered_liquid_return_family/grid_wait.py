"""On the native grid, send no command for 180 updates, then choose the exact recently played occurrence."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import source,original,soul

def run():
    h=source.HERE;bark=h.parent/'registered_hand_bottle_rules/bark'
    def call(seed,label,classes,peer,prepare):
        with TemporaryDirectory() as folder:
            driver=Path(folder)/'peer.py';code=peer.read_text()
            code=code.replace('or w==old:continue','or (w==old and not (root/"delay_elapsed").exists()):continue')
            code=code.replace('            rows.append(frame);old=w;', '''            if op=='choose':
                if not cfg.get('wait_requested'):
                    (root/'delay_request').write_text('180');cfg['wait_requested']=True
                    (root/'grid_before_hold').write_text(json.dumps(frame));continue
                if not (root/'delay_elapsed').exists():continue
                frame['initial_grid']=json.loads((root/'grid_before_hold').read_text())
                frame['elapsed_grid']=json.loads((root/'delay_elapsed').read_text())
            rows.append(frame);old=w;''')
            driver.write_text(code)
            return original.live.run(seed,'grid-wait-'+label,[*classes,bark/'SoulWatch.java'],driver,prepare)
    def save(_,doc):source.files.write(h/'GRID_WAIT_1301_4.json',doc)
    src=SimpleNamespace(HERE=h,files=SimpleNamespace(read=source.files.read,write=save,sha=source.files.sha))
    proxy=SimpleNamespace(**{k:getattr(original,k) for k in ('run','witness','room','cards')},live=SimpleNamespace(run=call))
    return bind(soul.run,source=src,original=proxy)((4,0))
if __name__=='__main__':print(run(),flush=True)
