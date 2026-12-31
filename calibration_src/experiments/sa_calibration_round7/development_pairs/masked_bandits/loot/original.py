"""Capture both vanilla settlements from an isolated original game process."""
from pathlib import Path
from tempfile import TemporaryDirectory
from ....deep_state.historical_routes.current.awakened.retail import run as capture

HERE=Path(__file__).resolve().parent
def run(sozu=False):
    with TemporaryDirectory() as folder:
        tmp=Path(folder)
        fixture=(HERE/'FixtureAwakened.java').read_text()
        if sozu:
            fixture=fixture.replace('stage=2;', 'stage=2;AbstractRoom.blizzardPotionMod=100;new com.megacrit.cardcrawl.relics.Sozu().instantObtain(player,player.relics.size(),false);')
        (tmp/'FixtureAwakened.java').write_text(fixture)
        (tmp/'peer.py').write_text((HERE/'peer.py').read_text().replace('SOZU=False','SOZU='+str(sozu)))
        capture.HERE=tmp
        capture.run(HERE/('ORIGINAL_SOZU.json.gz' if sozu else 'ORIGINAL.json.gz'))
if __name__=='__main__':
    import sys
    run('--sozu' in sys.argv)
