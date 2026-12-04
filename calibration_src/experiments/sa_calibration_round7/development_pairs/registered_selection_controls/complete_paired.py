from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import complete,paired,source
import traceback,sys
run=bind(paired.run,edition=complete)
if __name__=='__main__':
    failures=[];folder=source.HERE/'replays'/complete.interface_signature().state_sha256;folder.mkdir(parents=True,exist_ok=True)
    for file in sorted(source.HERE.glob(sys.argv[1] if sys.argv[1:] else 'RETAIL_*.json')):
        if 'native' not in file.name:
            old=source.files.read(file);w=old['rows'][0]['witness']
            if any(c[1] in ('Doubt','Shame') and c[3]==-3 for k in ('hand','draw','discard','exhaust') for c in w[k]):
                op=old['spec'][2];new=op.replace('later_','later_native_') if op.startswith('later_') else 'native_'+op
                successor=file.with_name(file.name.replace('_'+op+'_','_'+new+'_'));assert successor.is_file(),successor
                continue
        try:
            data=run(file);source.files.write(folder/file.name.replace('RETAIL','PAIR'),data);print(file.name,'OK',flush=True)
        except Exception:
            exc=traceback.format_exc();failures.append(dict(file=file.name,error=exc));print(file.name,exc.splitlines()[-1][:200],flush=True)
    if not sys.argv[1:]:source.files.write(folder/'PAIRED_ERRORS.json',failures)
    if failures:raise SystemExit(1)
