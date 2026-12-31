from pathlib import Path
import gzip,json
from ..reward import edition,source
from ...joint_reward_stops import elite_prefix
from ...following_combat.capture import replay,step
HERE=Path(__file__).resolve().parent
def plan():
    native=source.campaign.read(source.CASE);j=native['job']
    recorded=json.load(gzip.open(source.HERE/'RUN.json.gz'))
    assert recorded['reason']=='loss' and len(recorded['actions'])==315
    e,s,f=replay(edition,j,[]);rows=[]
    for a in recorded['actions']:
        prev=elite_prefix.snapshot(e,f);f=step(s,f,a)
        rows.append(dict(before=prev,action=a,after=elite_prefix.snapshot(e,f)))
    assert f.done
    source.campaign.write(HERE/'PLAN.json',dict(seed=j['seed'],job=j,edition=edition.__name__,signature=edition.interface_signature().state_sha256,
        completion='registered_route_ended',simulation_outcome=recorded['reason'],rows=rows))
if __name__=='__main__':plan()
