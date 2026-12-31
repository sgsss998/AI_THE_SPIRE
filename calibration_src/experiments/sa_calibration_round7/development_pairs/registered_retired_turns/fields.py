from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess
from ..registered_turn_casualties import fields as old
from .original import HERE
NAMES=('monsters.exordium.LouseDefensive','monsters.exordium.LouseNormal','monsters.exordium.JawWorm',
       'monsters.city.Chosen','monsters.exordium.FungiBeast','monsters.exordium.Cultist')
def run():
    with TemporaryDirectory() as tmp:
        j,props,cp=old.compile_sources(Path(tmp),old.HERE/'RetailFields.java')
        lines=subprocess.run([j,*props,'-cp',cp,'RetailFields',*NAMES],capture_output=True,text=True,check=True).stdout.splitlines()
    old.survey.d.write(HERE/'GAME_FIELDS.json',dict(retail=old.digest(old.R6/'game/desktop-1.0.jar'),classes=lines))
if __name__=='__main__':run()
