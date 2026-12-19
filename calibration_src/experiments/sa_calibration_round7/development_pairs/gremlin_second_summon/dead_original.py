from . import original
from .position import HERE,campaign
from ..discovery_mechanics import live
import json
def run():
    p=campaign.read(HERE/'POSITION.json');seed=p['job']['seed']
    def prepare(root,display):
        cfg=dict(seed=seed,ai_before=p['before']['ai'],hp_before=p['before']['hp']);f=root/'config';f.write_text(json.dumps(cfg))
        (root/'plan').write_text(json.dumps(dict(display=display)))
        return ['-Dspire.r7.secondLeader='+str(f)]
    proof=live.run(seed,'second-leader-dead',[HERE/'FixtureLeader.java'],HERE/'dead_peer.py',prepare)
    assert [x['target'] for x in proof['rows']]==[2,4,5,6]
    for r in proof['rows'][:3]:assert r.get('error') or r.get('unchanged')
    assert proof['rows'][-1]['after']['hp']==[16,7,0,22,0,0,104]
    proof['peer_sha256']=campaign.sha(HERE/'dead_peer.py');campaign.write(HERE/'CORPSE_INPUTS.json',proof)
if __name__=='__main__':run()
