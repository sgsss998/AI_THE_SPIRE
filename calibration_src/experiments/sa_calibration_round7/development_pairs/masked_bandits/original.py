from pathlib import Path
from tempfile import TemporaryDirectory
from ...deep_state.historical_routes.current.awakened.retail import run as capture
HERE=Path(__file__).resolve().parent
def run(victim,mode="strike"):
    suffix='' if mode=='strike' else '-'+mode
    path=HERE/f'original-{victim}{suffix}.json.gz'
    if path.exists():return
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        for name,key in (('peer.py','VICTIM=0'),('FixtureAwakened.java','==VICTIM')):
            new=f'VICTIM={victim}' if name=='peer.py' else f'=={victim}'
            code=(HERE/name).read_text().replace(key,new)
            if mode in ('poison','marked_strike'):
                code=code.replace('/* SOURCE_POWERS */','m.powers.add(new com.megacrit.cardcrawl.powers.PoisonPower(m,p,6));')
                if mode=='poison':code=code.replace('MODE="strike"','MODE="poison"')
            (folder/name).write_text(code)
        capture.HERE=folder;capture.run(path)
if __name__=='__main__':
    import sys
    if len(sys.argv)>1:run(2,sys.argv[1])
    else:
        for i in range(3):run(i)
