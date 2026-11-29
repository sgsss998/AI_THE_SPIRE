import json
from .position import HERE,campaign,position
from ..discovery_mechanics import live

def run():
    natural=campaign.read(HERE/'CARD_SOURCE.json');s=campaign.read(position.HERE/'POSITION.json');nextpos=campaign.read(HERE/'POSITION.json');seed=s['job']['seed']
    def prep(root,display):
        cfg=dict(seed=seed,ai_before=s['before']['ai'],hp_before=s['before']['hp'],next_ai=nextpos['before']['ai'],next_hp=nextpos['before']['hp'],natural=natural)
        (root/'config').write_text(json.dumps(cfg));(root/'plan').write_text(json.dumps(dict(display=display,hand=natural['hand'])))
        return ['-Dspire.r7.secondLeader='+str(root/'config')]
    z=live.run(seed,'leader-natural-dash',[position.HERE/'FixtureLeader.java',HERE/'WaveProbe.java',HERE/'NaturalHand.java'],HERE/'natural_peer.py',prep)
    rows=z['rows'];assert len(rows)==2
    damage=[m['current_hp']-n['current_hp'] for m,n in zip(rows[0]['native']['combat_state']['monsters'],rows[1]['native']['combat_state']['monsters'],strict=True)]
    assert damage[4]>0 and sum(damage)==damage[4]
    z.update(actual_damage=damage,registered_source=campaign.sha(HERE/'CARD_SOURCE.json'),peer_sha256=campaign.sha(HERE/'natural_peer.py'))
    campaign.write(HERE/'ORIGINAL_DASH.json',z);print(damage)
if __name__=='__main__':run()
