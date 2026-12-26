"""Let the actual boss perform its earlier turns before restoring the retained HP, poison and equipment."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from . import original

def replace_once(s,old,new):
    if s.count(old)!=1:raise ValueError(old)
    return s.replace(old,new)

def run(label):
    i,hp,poison,specimen=original.PLANS[label]
    c=original.campaign.read(original.old.HERE/f'CASE_{i}.json')
    snap=c['before'][-1]['frame']
    turn=snap['rows']['turn']+1
    held=[original.relic_class(n) for n,_ in snap['relics'] if n!='THE_SPECIMEN' or specimen]
    cfg=dict(index=i,seed=c['job']['seed'],hp=hp,poison=poison,held=held,split=hp-poison<=75,warmup_turn=turn)
    java=replace_once((original.HERE/'ThresholdPosition.java').read_text(),'p.hand.size()<7',
        'com.megacrit.cardcrawl.actions.GameActionManager.turn!=cfg.get("warmup_turn").getAsInt() || p.hand.size()<5')
    peer=replace_once((original.HERE/'peer.py').read_text(),'started=False;rows=[]','started=False;warmups=[];rows=[]')
    peer=replace_once(peer,'status=status,rows=rows','status=status,warmups=warmups,rows=rows')
    peer=replace_once(peer,'            if not rows:',"""            if not rows and hp==[150] and row['turn']<plan['warmup_turn'] and 'end' in rights:
                if not warmups or warmups[-1]['turn']!=row['turn']:
                    warmups.append(dict(row,command='end'));save('running');print('end',flush=True)
                continue
            if not rows:""")
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.split.threshold='+str(root)]
    with TemporaryDirectory() as tmp:
        stage=Path(tmp);fixture=stage/'ThresholdPosition.java';fixture.write_text(java)
        controller=stage/'peer.py';controller.write_text(peer)
        result=original.live.run(cfg['seed'],'boss-threshold-history-'+label,[fixture],controller,prepare)
        result.update(plan=cfg,peer=original.campaign.sha(controller))
    assert len(result['warmups'])==turn-1 and result['rows'][0]['turn']==turn
    original.campaign.write(original.HERE/f'HISTORICAL_{label}.json',result)
    print(label,[x['actors'][0]['intent'] for x in result['warmups']],result['rows'][0]['actors'][0]['move_id'],
           result['at_enemy_turn'],flush=True)
if __name__=='__main__':
    import sys
    for label in sys.argv[1:] or original.PLANS:run(label)
