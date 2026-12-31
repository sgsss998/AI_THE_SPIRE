"""Replay the registered Big Fish development seeds on the installed game from Neow."""
from ..mushroom_discard_picker.from_neow.original import run as original
from ..joint_reward_stops.elite_prefix import snapshot
from . import capture

def run(index):
    case=capture.campaign.read(capture.HERE/f'CASE_{index}.json')
    e,s,f=capture.capture.replay(capture.edition,case['job'],[])
    rows=[]
    for action in case['actions']:
        before=snapshot(e,f);f=capture.capture.step(s,f,action)
        rows.append(dict(before=before,action=action,after=snapshot(e,f)))
    dest=capture.HERE/str(index)
    dest.mkdir(exist_ok=True)
    path=dest/'PLAN.json'
    if (dest/'ELITE_NATURAL.json').exists():raise FileExistsError('Preserve existing original run')
    capture.campaign.write(path,dict(seed=case['job']['seed'],job=case['job'],edition=capture.edition.__name__,
        signature=capture.edition.interface_signature().state_sha256,completion='registered_route_ended',rows=rows))
    original(path)

if __name__=='__main__':
    import sys
    for arg in sys.argv[1:]:run(int(arg))
