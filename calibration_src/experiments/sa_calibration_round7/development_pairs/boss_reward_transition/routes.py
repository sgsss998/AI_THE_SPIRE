from . import repro,edition,wide
from ..v77 import campaign as narrow_runner
from ...deep_state.historical_routes.current.build_paths.panache.wide import campaign as wide_runner
from ..rescore import score
from ... import campaign
import json,sys
def run(kind):
    rt,runner=(wide,wide_runner) if kind=='wide' else (edition,narrow_runner)
    j,prefix=repro.inputs();_,text=runner.worker(j,rt.__name__,2000);r=json.loads(text);end=score(r)
    assert end['repeat'] and r['actions'][:len(prefix)]==prefix and r['actions'][len(prefix)]==171
    campaign.write(repro.HERE/f'ROUTE-{kind}.json',dict(job=j,signature=rt.interface_signature().state_sha256,input_dimensions=[rt.interface_signature().observation_dimension,rt.interface_signature().actions],full_old_prefix=len(prefix),proceed=r['actions'][len(prefix)],after=end,inputs=r['actions']))
    print(kind,end['reason'],end['floor'],end['actions'],end['cause'],flush=True)
if __name__=='__main__':
    for kind in sys.argv[1:]:run(kind)
