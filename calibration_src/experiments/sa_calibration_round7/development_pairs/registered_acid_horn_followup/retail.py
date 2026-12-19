"""Call installed retail targeting methods directly; only the local test fixture is compiled."""
import json,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from ...background_native import offscreen_probe as retail
from .source import HERE

def run():
    jar=retail.R6/'game/desktop-1.0.jar'
    assert retail.digest(jar)==retail.RETAIL
    source=HERE/'RetailTargets.java'
    with TemporaryDirectory() as temp:
        root=Path(temp);java,props,cp=retail.compile_sources(root,source)
        proc=subprocess.run([java,*props,'-cp',cp,'RetailTargets'],cwd=root,text=True,capture_output=True,timeout=60)
        if proc.returncode:raise RuntimeError(proc.stderr[-2000:] or proc.stdout[-1800:])
        rules=[x for x in proc.stdout.splitlines() if x.startswith(('SURVIVOR','BOTH','LAST'))]
        assert rules==['SURVIVOR\t2\t64','BOTH\t0\t2','LAST\tNO_TARGET']
    (HERE/'RETAIL_TARGETS.json').write_text(json.dumps(dict(game=retail.digest(jar),fixture=retail.digest(source),
           game_methods=['MonsterGroup.areMonstersBasicallyDead','MonsterGroup.getRandomMonster'],checks=rules),
           indent=2)+'\n')
    print(rules,flush=True)
if __name__=='__main__':run()
