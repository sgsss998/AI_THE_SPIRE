from . import original
import json
def run():
    h=original.HERE;cfg=original.source.campaign.read(h/'INPUT.json')
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display,target=2)))
        return ['-Dr7.split.threshold='+str(root)]
    r=original.live.run(cfg['seed'],'specimen-original-terminal',[original.source.parent.HERE/'ThresholdPosition.java',h/'DescendantPosition.java'],h/'terminal_peer.py',prepare)
    r.pop('last',None);assert r['rows'][-1]['ui']=='GAME_OVER' and r['rows'][-1]['hp']==0
    r.update(input=original.source.campaign.sha(h/'INPUT.json'),peer=original.source.campaign.sha(h/'terminal_peer.py'))
    original.source.campaign.write(h/'TERMINAL.json',r);print(r['rows'][-1]['outcome'],flush=True)
if __name__=='__main__':run()
