"""Keep the independent snapshot and actual target-object callback for a controlled nine-position original input."""
from pathlib import Path
import json
from ..position import HERE as PREV,position,campaign
from ...discovery_mechanics import live
HERE=Path(__file__).resolve().parent

def run():
    cfg=campaign.read(PREV/'CARD_SOURCE.json');old=campaign.read(position.HERE/'POSITION.json');nextpos=campaign.read(PREV/'POSITION.json');seed=old['job']['seed']
    def prepare(root,display):
        conf=dict(seed=seed,ai_before=old['before']['ai'],hp_before=old['before']['hp'],next_ai=nextpos['before']['ai'],next_hp=nextpos['before']['hp'],natural=cfg)
        native=root/'oracle';native.mkdir()
        (root/'config').write_text(json.dumps(conf));(root/'plan').write_text(json.dumps(dict(display=display,hand=cfg['hand'])))
        return ['-Dspire.r7.secondLeader='+str(root/'config'),'-Dspire.oracle.launch_id=gremlin-controlled-nine','-Dspire.oracle.enable=true','-Dspire.oracle.capture.enable=true','-Dspire.oracle.dir='+str(native)]
    z=live.run(seed,'leader-independent-menu',[position.HERE/'FixtureLeader.java',PREV/'WaveProbe.java',HERE/'NaturalHand.java',HERE/'NativeMenu.java'],HERE/'rights_peer.py',prepare)
    z['peer_sha256']=campaign.sha(HERE/'rights_peer.py')
    campaign.write(HERE/'ORIGINAL_RIGHTS.json',z);print(z['callbacks'][0]['data']['target'],flush=True)
if __name__=='__main__':run()
