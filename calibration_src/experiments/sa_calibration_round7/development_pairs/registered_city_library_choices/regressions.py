"""Run the new hook together with the old published Library and its five installed-game branches."""
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_library_effects import verify as old
from . import candidate,source
wrapped=candidate.wrap(old.edition)

def before(index):
    _,engine,session,frame=old.source.position(index,wrapped)
    return engine,session,frame,source.files.read(old.source.HERE/f'SOURCE_{index}.json')
check=bind(old.check_one,before=before,edition=wrapped)
def run(index):
    outcome=[]
    for branch in old.original.PLANS[index]:
        data=check(index,branch);outcome.append(data)
    source.files.write(source.HERE/f'REGRESSION_{index}.json',dict(parent=old.edition.interface_signature().state_sha256,
                      signature=wrapped.interface_signature().state_sha256,branches=outcome))
    print(index,[x['states'] for x in outcome],flush=True)
if __name__=='__main__':
    for item in sys.argv[1:]:run(int(item))
