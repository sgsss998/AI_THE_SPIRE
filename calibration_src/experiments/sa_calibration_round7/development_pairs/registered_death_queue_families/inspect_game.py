from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from ...background_native.offscreen_probe import compile_sources,R6,digest
from . import survey
def run():
    methods={'monsters.AbstractMonster':['damage','die'],'powers.CurlUpPower':['onAttacked'],
             'actions.common.GainBlockAction':['update'],'actions.common.LoseHPAction':['update']}
    result={}
    with TemporaryDirectory() as tmp:
        java,props,cp=compile_sources(Path(tmp),survey.HERE/'Inspect.java')
        for cls,names in methods.items():
            p=subprocess.run([java,*props,'-cp',cp,'Inspect','com.megacrit.cardcrawl.'+cls,*names],capture_output=True,text=True,check=True);result[cls]=p.stdout.splitlines()
    survey.d.write(survey.HERE/'RETAIL_METHODS.json',dict(jar=digest(R6/'game/desktop-1.0.jar'),methods=result))
if __name__=='__main__':run()
