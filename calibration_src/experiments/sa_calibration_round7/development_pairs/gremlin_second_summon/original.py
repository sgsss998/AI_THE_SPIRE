from .position import HERE,campaign
from ..discovery_mechanics import live
import json,sys

def one(target):
    p=HERE/'POSITION.json';initial=campaign.read(p);seed=initial['job']['seed'];out=HERE/f'ORIGINAL_{target}.json'
    def prepare(root,display):
        cfg=dict(seed=seed,ai_before=initial['before']['ai'],hp_before=initial['before']['hp']);config=root/'config';config.write_text(json.dumps(cfg))
        (root/'plan').write_text(json.dumps(dict(display=display,target=target)))
        return ['-Dspire.r7.secondLeader='+str(config)]
    record=live.run(seed,'second-leader-'+str(target),[HERE/'FixtureLeader.java'],HERE/'peer.py',prepare)
    pre,post=record['rows'];actors=pre['objects']
    assert [a['previous_object'] for a in actors]==[-1,0,1,-1,2,3,4],actors
    assert pre['hp']==[16,7,0,22,0,0,110],pre
    dead=[i for i,a in enumerate(actors) if a['dead']];assert dead==[2,4,5]
    differences=[a-b for a,b in zip(pre['hp'],post['hp'],strict=True)]
    assert differences[target]==6 and sum(differences)==6 and all(a['same_object']==i for i,a in enumerate(post['objects']))
    record.update(target=target,damage=differences,previous_input=campaign.sha(p),peer_sha=campaign.sha(HERE/'peer.py'))
    campaign.write(out,record);print(target,pre['hp'],differences,flush=True)
if __name__=='__main__':
    for t in (list(map(int,sys.argv[1:])) or [0,1,3,6]):one(t)
