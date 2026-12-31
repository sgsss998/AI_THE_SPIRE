import json
from .position import HERE,campaign
from ..gremlin_second_summon.position import HERE as PREVIOUS
from ..discovery_mechanics import live

def run():
    source=campaign.read(PREVIOUS/'POSITION.json');third=campaign.read(HERE/'POSITION.json')
    seed=source['job']['seed']
    def prepare(root,display):
        conf=dict(seed=seed,ai_before=source['before']['ai'],hp_before=source['before']['hp'],next_ai=third['before']['ai'],next_hp=third['before']['hp'])
        (root/'config').write_text(json.dumps(conf));(root/'plan').write_text(json.dumps(dict(display=display)))
        return ['-Dspire.r7.secondLeader='+str(root/'config')]
    record=live.run(seed,'leader-repeated-summons',[PREVIOUS/'FixtureLeader.java',HERE/'WaveProbe.java'],HERE/'peer.py',prepare)
    record['peer_sha256']=campaign.sha(HERE/'peer.py')
    campaign.write(HERE/'ORIGINAL_WITH_RNG.json',record)
    print([(r['count'],r['mode'],r.get('input')) for r in record['rows']])
if __name__=='__main__':run()
