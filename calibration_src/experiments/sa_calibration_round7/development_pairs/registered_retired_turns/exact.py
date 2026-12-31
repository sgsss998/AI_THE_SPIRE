"""For multi-turn fixtures, restore prior moves, base energy and current monster fields."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json,sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import original
from ..registered_turn_casualties.original import MOVES
ROOM=original.HERE/'exact'
NAMES=dict(MOVES,GREEN_LOUSE_SPIT_WEB='WEAKEN',RED_LOUSE_GROW='STRENGTHEN',JAW_WORM_BELLOW='BELLOW')
ENERGY={'PHILOSOPHERS_STONE','VELVET_CHOKER','SOZU'}

def run(i,ready_energy=False):
    ROOM.mkdir(exist_ok=True)
    _,_,c,_=original.origin(i);snap=c['before'];native=original.early.previous.live.run
    def prepared(seed,label,classes,peer,setup):
        def config(home,display):
            flags=setup(home,display);p=home/'plan';cfg=json.loads(p.read_text())
            cfg['base_energy']=3+sum(name in ENERGY for name,_ in snap['relics'])
            cfg['has_hex']=snap['player'].get('status_hex',0)!=0
            for a,h in zip(cfg['actors'],snap['hidden']['rows'],strict=True):
                a['prior_moves']=[NAMES[m] for m in (h['last_name'],h['move_name']) if m!='INVALID']
            p.write_text(json.dumps(cfg));return flags
        with TemporaryDirectory() as temp:
            patch=Path(temp)/'CurlRoom.java';src=classes[0].read_text();hook='p.hand.refreshHandLayout();'
            assert src.count(hook)==1
            restore=(original.HERE/'restore_fields.txt').read_text()
            if ready_energy:
                restore=restore.replace('p.energy.energyMaster=plan.get("base_energy").getAsInt();',
                    'p.energy.energyMaster=plan.get("base_energy").getAsInt();p.energy.energy=p.energy.energyMaster;')
            patch.write_text(src.replace(hook,restore+hook))
            return native(seed,'ordered-'+label,[patch,*classes[1:]],peer,config)
    previous=SimpleNamespace(**dict(vars(original.early.previous),live=SimpleNamespace(run=prepared)))
    early=SimpleNamespace(**dict(vars(original.early),previous=previous))
    bind(original.run,HERE=ROOM,early=early)(i)
    p=ROOM/f'ORIGINAL_{i}.json';doc=original.capture.d.read(p)
    doc['restoration']=dict(archive=original.capture.d.sha(original.HERE/'GAME_FIELDS.json'),base_energy=3+sum(name in ENERGY for name,_ in snap['relics']),
                            prior_moves=[[NAMES[m] for m in (z['last_name'],z['move_name']) if m!='INVALID'] for z in snap['hidden']['rows']])
    original.capture.d.write(p,doc)
if __name__=='__main__':
    errors=[]
    for i in map(int,sys.argv[1:]):
        try:run(i)
        except RuntimeError as ex:
            file=Path(str(ex));errors.append((i,str(ex)))
            if file.is_file():(ROOM/f'ORIGINAL_{i}_diagnostic.txt').write_bytes(file.read_bytes())
            print('stopped',i,str(ex),flush=True)
    if errors:raise RuntimeError(errors)
