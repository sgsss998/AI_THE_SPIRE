from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from ...background_native.offscreen_probe import compile_sources,R6,digest
from . import source
def run():
    evidence={}
    with TemporaryDirectory() as t:
        java,props,cp=compile_sources(Path(t),source.HERE/'RetailMoves.java')
        for n in ('SlimeBoss','SpikeSlime_L','AcidSlime_L'):
            p=subprocess.run([java,*props,'-cp',cp,'RetailMoves','com.megacrit.cardcrawl.monsters.exordium.'+n],capture_output=True,text=True,check=True)
            evidence[n]=p.stdout.splitlines()
    source.survey.campaign.write(source.HERE/'GAME_MOVES.json',dict(retail=digest(R6/'game/desktop-1.0.jar'),methods=evidence))
if __name__=='__main__':run()
