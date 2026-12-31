"""Replay the real Bonfire through its two introductory choices and its UUID-bound sacrifice."""
import json,sys
from .position import load,HERE
from ..event_deck_selection import live
from ... import campaign as files
SCRIPTS={
 (6199,'common'):['intro','offer','deny_use0','deny_cancel','physical14','undo','physical23','confirm','leave'],
 (6199,'uncommon'):['intro','drop0','offer','physical20','confirm','leave'],
 (9627,'curse'):['intro','offer','physical24','drop1','undo','physical20','confirm','leave'],
 (9627,'rare'):['intro','offer','deny_use0','deny_use1','deny_past_end','drop0','physical24','confirm','leave']}
def run(index,label):
    q=load(index);v=q['after'];scripts=SCRIPTS[index,label]
    assert all(not m for _,_,m,_ in v['master'])
    cls={c['id']:c['cls'] for c in files.read(HERE.parent/'registered_bandit_mask_loot/ORIGINAL_HOOKS.json')['relics'].values()}
    cfg=dict(seed=str(q['job']['seed']),stats=v['stats'],keys=v['keys'],belt=v['belt'],held=[[cls[k],n+1] for k,n in v['held']],deck=[c[:2] for c in v['master']],refs=v['refs'],rng=list(map(str,v['rng'])),event='shrines.Bonfire',id='Bonfire Elementals',script=scripts)
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan'),'-Dr7.bonfiretrace='+str(root/'trace')]
    out=live.run(q['job']['seed'],f'bonfire-{index}-{label}',[HERE.parent/'event_deck_selection/EventPosition.java',HERE.parent/'registered_bonfire_city/BonfireTrace.java'],HERE/'bonfire_peer.py',setup)
    out.pop('last',None);rows=out['rows'];b=rows[0];end=rows[-1];assert end['ui']=='MAP' and [r['op'] for r in rows[:-1]]==scripts
    target=int([op[8:] for op in scripts if op.startswith('physical')][-1]);assert b['deck'][:target]+b['deck'][target+1:]==end['deck'] and b['rng']==end['rng']
    lookup={c[2]:j for j,c in enumerate(b['deck'])};positions=[lookup[c[2]] for c in next(r['shown'] for r in rows if r['ui']=='GRID')]
    assert positions==[c[2] for c in v['source_rows']]
    for row in rows:
        if row['ui']=='GRID':assert not row['cancel'] and row['purge']
        for name,can_use,can_discard in row['belt']:assert not can_use and can_discard==(name!='Potion Slot')
    assert [d[0] for d in out['denied']]==[op for op in scripts if op.startswith('deny')]
    out.update(index=index,branch=label,physical_positions=positions,confirmed_position=target,position_hash=files.sha(HERE/f'POSITION_{index}.json'))
    files.write(HERE/f'BONFIRE_{index}_{label}.json',out);print(index,label,len(rows),target,end['stats'],flush=True)
if __name__=='__main__':
    import sys
    picks=[(int(v.split(':')[0]),v.split(':')[1]) for v in sys.argv[1:]] or SCRIPTS
    for i,k in picks:run(i,k)
