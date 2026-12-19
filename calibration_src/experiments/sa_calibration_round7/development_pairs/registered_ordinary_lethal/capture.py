"""Retain same-version live opponents, pre-input queues, bodies and actual new casualties."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ..registered_death_queue_families import survey
from ..registered_corpse_hand_selection.paired import inputs
from ..registered_liquid_return_family.source import snapshot
from ..registered_chests_and_transforms import edition
from ..following_combat.capture import replay,step
import sys
HERE=Path(__file__).resolve().parent
def run(i):
    c,actions=inputs(i);e,s,f=replay(edition,c['job'],actions[:-1])
    def view(f):return dict(snapshot(e,f),page=f.page,gaps=f.action_gaps)
    before=view(f);a=actions[-1];after=view(step(s,f,a))
    survey.d.write(HERE/f'CASE_{i}.json',dict(index=i,job=c['job'],signature=edition.interface_signature().state_sha256,old=len(actions),route=c['route'],action=a,before=before,after=after))
    print(i,[(m['id'],m['hp'],m['powers']) for m in before['rows']['rows']],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:])))
