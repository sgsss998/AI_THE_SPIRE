from pathlib import Path
from tempfile import TemporaryDirectory
import json
from . import original
def run():
    h=original.HERE;cfg=original.source.campaign.read(h/'INPUT.json')
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display,target=2)))
        return ['-Dr7.split.threshold='+str(root)]
    java=[original.source.parent.HERE/'ThresholdPosition.java',h/'DescendantPosition.java',h/'RollAudit.java']
    with TemporaryDirectory() as tmp:
        peer=Path(tmp)/'peer.py'
        text=(h/'peer.py').read_text().replace('rows=rows,last=last','rows=rows,rolls=(root/"rolls").read_text().splitlines() if (root/"rolls").exists() else []')
        peer.write_text(text)
        r=original.live.run(cfg['seed'],'specimen-parent-move',java,peer,prepare)
        r['peer']=original.source.campaign.sha(peer)
    r['source_input']=original.source.campaign.sha(h/'INPUT.json')
    original.source.campaign.write(h/'ROLLS.json',r);print(r['rolls'],flush=True)
if __name__=='__main__':run()
