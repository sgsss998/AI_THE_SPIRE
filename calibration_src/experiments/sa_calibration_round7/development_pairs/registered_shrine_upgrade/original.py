"""Exercise the ordinary shrine with the exact registered permanent deck, belt, and keys."""
from . import source
from ..event_deck_selection import live
from ... import campaign
import json,sys

HERE=source.HERE
SCRIPTS={
    'retain':['upgrade','physical2','undo','physical5','confirm','leave'],
    'discard':['upgrade','physical2','drop0','undo','physical35','confirm','leave'],
    'negative':['upgrade','deny_use','deny_confirm','deny_past_end','physical2','confirm','leave'],
}

def run(label):
    record=campaign.read(HERE/'SOURCE.json');q=record['before']
    classes={s['id']:s['cls'] for s in campaign.read(HERE.parent/'registered_bandit_mask_loot/ORIGINAL_HOOKS.json')['relics'].values()}
    assert all(not m and not b for _,_,m,b in q['master'])
    cfg=dict(seed=str(record['job']['seed']),stats=q['stats'],keys=q['keys'],belt=q['belt'],
             held=[[classes[k],v+1] for k,v in q['held']],deck=[c[:2] for c in q['master']],
             refs=[0]*3,rng=list(map(str,q['rng'])),event='shrines.UpgradeShrine',id='Upgrade Shrine',script=SCRIPTS[label])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan'),'-Dr7.upgradetrace='+str(root/'trace')]
    out=live.run(record['job']['seed'],'registered-F38-'+label,[HERE.parent/'event_deck_selection/EventPosition.java',HERE/'UpgradeTrace.java'],HERE/'peer.py',prepare)
    out.pop('last',None);rows=out['rows']
    assert rows[-1]['ui']=='MAP' and [r['op'] for r in rows[:-1]]==SCRIPTS[label]
    positions=[int(op[8:]) for op in SCRIPTS[label] if op.startswith('physical')]
    before=rows[0]['deck'];after=rows[-1]['deck']
    assert len(before)==len(after)==36 and all(a[0]==b[0] and a[2]==b[2] and b[1]==a[1]+int(i==positions[-1]) for i,(a,b) in enumerate(zip(before,after,strict=True)))
    assert rows[-1]['stats']==rows[0]['stats'] and rows[-1]['rng']==rows[0]['rng']
    for row in rows:
        if row['ui']=='GRID':
            assert row['upgrade'] and len(row['shown'])==33
            if row['belt'][0][0]=='LiquidMemories':assert not row['belt'][0][1] and row['belt'][0][2]
    out.update(source_case=campaign.sha(HERE/'SOURCE.json'),selected=positions[-1])
    campaign.write(HERE/f'ORIGINAL_{label}.json',out)
    print(label,len(rows),out['denied'],flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:] or SCRIPTS:run(arg)
