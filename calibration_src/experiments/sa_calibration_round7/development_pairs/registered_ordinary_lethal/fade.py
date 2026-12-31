"""Keep the original decision open and watch death timers without sending any gameplay input."""
from pathlib import Path
from types import SimpleNamespace
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import original
def run(i):
    c=original.survey.d.read(original.capture.HERE/f'CASE_{i}.json');slot=(c['action']-10)//10
    def native(seed,label,classes,peer,prepare):
        def setup(root,display):return [*prepare(root,display),'-Dr7.hornslot='+str(slot)]
        code=peer.read_text().replace("            if op=='stop':save('settled',frame);return","""            if op=='stop':
                while time.monotonic()<limit:
                    file=root/'fade'
                    traces=[json.loads(x) for x in file.read_text().splitlines() if x.endswith('}')] if file.exists() else []
                    if traces and traces[-1]['tick']>=210:break
                    time.sleep(.07)
                frame['wait_updates']=traces;save('settled',frame);return""")
        peer.write_text(code)
        return original.old.previous.live.run(seed,label+'-wait',[*classes,original.old.HERE/'Frames.java'],peer,setup)
    older=SimpleNamespace(**dict(vars(original.old.previous),live=SimpleNamespace(run=native)))
    old=SimpleNamespace(**dict(vars(original.old),previous=older))
    bind(original.run,old=old)(str(i)+'/fade')
if __name__=='__main__':
    for n in sys.argv[1:]:run(int(n))
