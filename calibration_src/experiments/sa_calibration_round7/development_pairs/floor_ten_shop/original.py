import json
import sys
from experiments.common_relic193.pools import core_pools
from ..event_deck_selection import live
from . import source

PLANS={
 'shard_card':['open','prismatic shard','backstab','leave'],
 'card_shard':['open','backstab','prismatic shard','leave'],
 'liquid_first':['open','liquid bronze','try0','poison potion','drop0','leave'],
 'empty_exit':['open','leave'],
}
def run(label):
    row=source.campaign.read(source.HERE/'SOURCE.json')['rows'][2];start=source.campaign.read(source.HERE/'POSITION.json')
    seed=start['job']['seed'];ids=core_pools()[0]
    cfg=dict(seed=str(seed),stats=row['stats'],approach=source.campaign.read(source.HERE/'SOURCE.json')['rows'][0]['stats'],held=[[ids[n],k] for n,k in row['held']],deck=row['deck'],
             position=start['before'],plan=PLANS[label])
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.prism='+str(root)]
    r=live.run(seed,'floor-ten-shard-'+label,[source.HERE/'ShardShop.java'],source.HERE/'peer.py',prepare)
    r.update(plan=PLANS[label],position_sha256=source.campaign.sha(source.HERE/'POSITION.json'),peer_sha256=source.campaign.sha(source.HERE/'peer.py'))
    source.campaign.write(source.HERE/('ORIGINAL_'+label+'.json'),r)
    print(label,[(v['label'],v['gold'],v['physical']['bank_active'],v['physical']['max_orbs']) for v in r['rows']],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:] or PLANS:run(name)
