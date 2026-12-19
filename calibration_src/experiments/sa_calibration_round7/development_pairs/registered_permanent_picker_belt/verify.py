"""Check the exact selected occurrence, original effects and timed returns against one frozen edition."""
from . import source,complete,clock_tests,full_paired,paired_smith,controls
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
import traceback

def run():
    sig=complete.interface_signature().state_sha256;folder=source.HERE/'replays'/sig;folder.mkdir(parents=True,exist_ok=True);fail=[]
    def check(path,fn):
        try:fn(path);print(path.name,'OK',flush=True)
        except Exception:
            msg=traceback.format_exc();fail.append(dict(file=path.name,error=msg));print(path.name,msg.splitlines()[-1][:180],flush=True)
    for p in sorted(source.HERE.glob('RETAIL_*.json')):
        check(p,lambda file:source.files.write(folder/file.name.replace('RETAIL','PAIR'),full_paired.one(file)))
    for p in sorted(source.HERE.glob('CAUSAL_[0-9]*.json')):check(p,clock_tests.check)
    smith=bind(paired_smith.run,smith_edition=complete)
    for p in sorted(source.HERE.glob('SMITH_*.json')):
        check(p,lambda file:smith(file,folder))
    try:controls.run()
    except Exception:fail.append(dict(file='controls.py',error=traceback.format_exc()))
    source.files.write(folder/'VERIFICATION_ERRORS.json',fail);print('failures',len(fail),flush=True)
    if fail:raise SystemExit(1)
if __name__=='__main__':run()
