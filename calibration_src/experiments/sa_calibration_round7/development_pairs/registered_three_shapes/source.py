"""Recover both adjacent physical combat states of the floor 39 block, including draw order and physical moves."""
from pathlib import Path
import gzip,json
from ..registered_shrine_upgrade import source as previous,edition
from ..registered_enemy_exits.source import inventory
from ..registered_exploder_timer import candidate as timers
from ..following_combat.capture import replay,step
from ..fixed_hand_bottles.session import reader
from ... import campaign

HERE=Path(__file__).resolve().parent
def inputs():
    src=previous.HERE/'ROUTE.json.gz'
    assert campaign.read(previous.HERE/'NATURAL.json')['archive']==campaign.sha(src)
    return previous.inputs()[0],json.loads(gzip.decompress(src.read_bytes()))['actions']
def snapshot(e,f):
    out=inventory(e,f)
    out['exhaust']=reader().exhaust(e._source._env)
    out['moves']=timers.reader().read(e._source._env,f.engine_steps)
    out['timers']=list(f.state.vector[3652:3657])
    return out
def run():
    job,actions=inputs();e,s,f=replay(edition,job,actions[:-1]);before=snapshot(e,f)
    after=snapshot(e,step(s,f,actions[-1]))
    data=dict(job=job,steps=len(actions),sig=edition.interface_signature().state_sha256,last_action=actions[-1],
              previous=campaign.sha(previous.HERE/'ROUTE.json.gz'),before=before,after=after)
    assert before['stats'][3]==39 and before['public']==[170] and after['gaps']==('death_boundary_unknown',)
    campaign.write(HERE/'CASE.json',json.loads(json.dumps(data)))
    print([(x['id'],x['hp'],x['powers']) for x in before['rows']['rows']],before['player'],before['moves'],flush=True)
if __name__=='__main__':run()
