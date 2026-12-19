from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import source,complete,paired
import sys,traceback
one=bind(paired.run,edition=complete)
if __name__=='__main__':
    failed=[];folder=source.HERE/'replays'/complete.interface_signature().state_sha256;folder.mkdir(parents=True,exist_ok=True)
    for p in sorted(source.HERE.glob(sys.argv[1] if sys.argv[1:] else 'RETAIL_*.json')):
        try:source.files.write(folder/p.name.replace('RETAIL','PAIR'),one(p));print(p.name,'OK',flush=True)
        except Exception:
            t=traceback.format_exc();failed.append(dict(file=p.name,error=t));print(p.name,t.splitlines()[-1][:220],flush=True)
    if not sys.argv[1:]:source.files.write(folder/'ERRORS.json',failed)
    if failed:raise SystemExit(1)
