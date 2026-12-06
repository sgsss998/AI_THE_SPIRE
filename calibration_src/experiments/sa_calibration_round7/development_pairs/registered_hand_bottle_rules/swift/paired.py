from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import source
from ..deferred import paired
from . import edition

source_files=SimpleNamespace(**{k:v for k,v in vars(source).items() if not k.startswith('__')})
source_files.HERE=edition.HERE
run=bind(paired.run,edition=edition,source=source_files)
if __name__=='__main__':
    for path in sorted(edition.HERE.glob('OTHER_*.json')):
        result=run(path)
        source.campaign.write(edition.HERE/path.name.replace('OTHER','PAIR'),result)
        print(path.name,len(result['rows']),flush=True)
