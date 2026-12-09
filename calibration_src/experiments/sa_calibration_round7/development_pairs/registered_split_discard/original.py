"""Start from a live Slime Boss, then choose and confirm an actual discard after a child splits."""
from pathlib import Path
import shutil,sys,json
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from time import sleep,monotonic
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_child_split_lifecycle import original as old
from . import source

def run(i,choice=110,discard_bottle=False):
    assert i in source.IDS and choice in (110,111)
    with TemporaryDirectory() as folder:
        home=Path(folder);name=f'CASE_{i}.json';spec=f'{i}_{choice}_172'
        shutil.copyfile(source.HERE/name,home/name)
        peer=(old.source.HERE/'peer.py').read_text()
        if discard_bottle:
            peer=peer.replace("p['block'])","p['block'],tuple(b['id'] for b in g['potions']))")
        (home/'peer.py').write_text(peer)
        bound=SimpleNamespace(HERE=home,survey=old.source.survey)
        def execute(seed,label,sources,driver,prepare):
            room=(home/'ShapesRoom.java')
            java=sources[0].read_text().replace('case "THIEVERY":','case "AFTER_IMAGE":return new AfterImagePower(owner,amount);case "THIEVERY":')
            room.write_text(java)
            def configure(folder,display):
                args=prepare(folder,display);p=folder/'plan';data=json.loads(p.read_text())
                if discard_bottle:data['commands'].insert(-2,'potion discard 0')
                p.write_text(json.dumps(data))
                return args
            result=old.old.live.run(seed,label+'-picker',[room,*sources[1:]],driver,configure)
            return result
        transport=SimpleNamespace(run=old.old.run,live=SimpleNamespace(run=execute),cards=old.old.cards,HERE=old.old.HERE)
        bind(old.run,source=bound,old=transport)(spec)
        result=home/f'ORIGINAL_{spec}.json'
        dest=source.HERE/(result.name if not discard_bottle else f'ORIGINAL_{i}_discard_{choice}_172.json')
        if discard_bottle:
            actual=json.loads(result.read_text());actual['inputs']['commands'].insert(-2,'potion discard 0')
            source.roster.d.write(dest,actual)
        else:shutil.copyfile(result,dest)

if __name__=='__main__':
    until=monotonic()+3600
    for i in (map(int,sys.argv[1:]) if len(sys.argv)>1 else source.IDS):
        while not (source.HERE/f'CASE_{abs(i)}.json').exists() or not (source.HERE.parent/'registered_mushroom_fruit/ORIGINAL_discard.json.gz').exists():
            if monotonic()>until:raise RuntimeError('Missing preceding native run or living boss snapshot')
            sleep(3)
        run(abs(i),discard_bottle=i<0)
