from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from ...background_native.offscreen_probe import compile_sources,R6,digest
from ..registered_death_queue_families import survey
HERE=Path(__file__).resolve().parent
names=('monsters.exordium.GremlinWizard','monsters.beyond.Spiker','monsters.beyond.Exploder','monsters.exordium.FungiBeast',
       'monsters.exordium.SpikeSlime_M','monsters.exordium.GremlinTsundere','monsters.city.TorchHead','monsters.city.TheCollector',
       'powers.WraithFormPower','powers.IntangiblePlayerPower','powers.MayhemPower','powers.MinionPower','monsters.AbstractMonster')
def run():
    with TemporaryDirectory() as t:
        java,props,cp=compile_sources(Path(t),HERE/'RetailFields.java')
        data=subprocess.run([java,*props,'-cp',cp,'RetailFields',*names],text=True,capture_output=True,check=True).stdout
    survey.d.write(HERE/'GAME_FIELDS.json',dict(retail=digest(R6/'game/desktop-1.0.jar'),classes=data.splitlines()))
if __name__=='__main__':run()
