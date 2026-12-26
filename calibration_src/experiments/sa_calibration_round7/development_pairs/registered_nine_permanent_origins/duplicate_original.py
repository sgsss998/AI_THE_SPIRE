"""Retain original UUIDs when Duplicator copies the registered upgraded or plain Cloak, or the Ascender's Bane."""
import json,sys
from .position import load,HERE
from ..event_deck_selection import live
from ... import campaign as files

def run(position):
    idx=2687;q=load(idx);v=q['before'];spec=files.read(HERE.parent/'registered_bandit_mask_loot/ORIGINAL_HOOKS.json')['relics'];classes={r['id']:r['cls'] for r in spec.values()}
    cfg=dict(seed=str(q['job']['seed']),stats=v['stats'],keys=v['keys'],belt=v['belt'],held=[[classes[k],n+1] for k,n in v['held']],deck=[c[:2] for c in v['master']],refs=v['refs'],rng=list(map(str,v['rng'])),event='shrines.Duplicator',position=position)
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dspire.r7.eventcards='+str(root/'plan')]
    out=live.run(q['job']['seed'],f'duplicate-2687-{position}',[HERE.parent/'event_deck_selection/EventPosition.java'],HERE.parent/'registered_duplicator/peer.py',setup)
    rows=[r['state'] for r in out['rows']];a,b=rows[0],rows[-1]
    assert b['screen']=='MAP' and a['stats']==b['stats'] and a['held']==b['held'] and [c[:2] for c in a['deck']]==cfg['deck']
    if position is None:assert b['deck']==a['deck']
    else:
        assert b['deck'][:-1]==a['deck'] and b['deck'][-1][:2]==a['deck'][position][:2] and b['deck'][-1][2] not in {c[2] for c in a['deck']}
        grid=next(r for r in rows if r['screen']=='GRID')
        assert grid['cards']==a['deck'] and not grid['confirm']
    out.update(position=position,index=idx,input=files.sha(HERE/f'POSITION_{idx}.json'));files.write(HERE/f'DUPLICATE_{position}.json',out);print(position,len(rows),flush=True)
if __name__=='__main__':
    for s in sys.argv[1:] or ('11','13','0','skip'):run(None if s=='skip' else int(s))
