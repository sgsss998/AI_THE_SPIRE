import gzip,json
from pathlib import Path
from .. import capture,edition
from ...joint_reward_stops.elite_prefix import snapshot
from ...following_combat.capture import replay,step
from ...combined_hand_and_sear import campaign

HERE=Path(__file__).resolve().parent
io=capture.campaign


def build(index,tag):
    path=capture.HERE/f'route-{index}.json.gz'
    route=json.load(gzip.open(path,'rt'))
    case=io.read(capture.HERE/f'CASE_{index}.json')
    assert route['reason']=='loss' and route['determinism']['matched'] and case['job']['seed']==route['seed']
    with campaign.geometry.for_runtime(edition),campaign.geometry.using(edition.interface_signature()):
        e,s,f=replay(edition,case['job'],[]);rows=[]
        for action in route['actions']:
            before=snapshot(e,f);f=step(s,f,action)
            rows.append(dict(before=before,action=action,after=snapshot(e,f)))
        assert f.done
    dest=HERE/(str(index)+'-'+tag);dest.mkdir(exist_ok=True)
    if (dest/'RESULT.json').exists():raise FileExistsError('An earlier original receipt is sealed here')
    plan=dict(index=index,signature=edition.interface_signature().state_sha256,seed=route['seed'],job=case['job'],inputs=io.sha(path),rows=rows)
    io.write(dest/'PLAN.json',plan)
    return dest,plan
