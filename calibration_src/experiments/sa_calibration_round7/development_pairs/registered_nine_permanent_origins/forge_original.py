"""Observe UUIDs, full upgrade candidate menus, potion rights and exact post-upgrade state in the retail forge."""
import json,sys
from .position import load,HERE
from ..event_deck_selection import live
from ... import campaign as files

def run(index,label):
    q=load(index);v=q['before'];bottle=next((j-1 for j in v['refs'] if j),None)
    first,last=(17,21) if index==6831 else (1,5)
    scripts=dict(retain=['upgrade','deny_cancel','deny_use','deny_past_end',f'physical{first}','undo',f'physical{last}','confirm','leave'],
                 drop=['upgrade',f'physical{last}','drop0','undo',f'physical{first if bottle is None else bottle}','confirm','leave'])
    script=scripts[label];assert all(not m for _,_,m,_ in v['master'])
    cls={c['id']:c['cls'] for c in files.read(HERE.parent/'registered_bandit_mask_loot/ORIGINAL_HOOKS.json')['relics'].values()}
    cfg=dict(seed=str(q['job']['seed']),stats=v['stats'],keys=v['keys'],belt=v['belt'],held=[[cls[k],n+1] for k,n in v['held']],deck=[c[:2] for c in v['master']],refs=v['refs'],rng=list(map(str,v['rng'])),event='shrines.AccursedBlacksmith',id='Accursed Blacksmith',script=script)
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan'),'-Dr7.upgradetrace='+str(root/'trace')]
    out=live.run(q['job']['seed'],f'forge-{index}-{label}',[HERE.parent/'event_deck_selection/EventPosition.java',HERE/'UpgradeTrace.java'],HERE.parent/'registered_shrine_upgrade/peer.py',setup)
    out.pop('last',None);rows=out['rows'];f=rows[0];end=rows[-1];assert end['ui']=='MAP' and [r['op'] for r in rows[:-1]]==script
    target=int([op[8:] for op in script if op.startswith('physical')][-1])
    assert [(c[0],c[1],c[2]) for c in end['deck']]==[(c[0],c[1]+(j==target),c[2]) for j,c in enumerate(f['deck'])]
    assert len({c[2] for c in f['deck']})==len(v['master']) and f['stats']==end['stats'] and f['rng']==end['rng']
    lookup={c[2]:j for j,c in enumerate(f['deck'])}
    slots=[lookup[c[2]] for c in next(r['shown'] for r in rows if r['ui']=='GRID')]
    assert slots==[item[2] for item in q['after']['source_rows']]
    for r in rows:
        if r['ui']=='GRID':
            assert not r['cancel'] and r['upgrade']
            assert not r['belt'][0][1] and r['belt'][0][2]==(r['belt'][0][0]!='Potion Slot')
    assert [d[0] for d in out['denied']]==[op for op in script if op.startswith('deny')]
    out.update(index=index,branch=label,physical_positions=slots,confirmed_position=target,position_hash=files.sha(HERE/f'POSITION_{index}.json'))
    files.write(HERE/f'FORGE_{index}_{label}.json',out);print(index,label,len(rows),target,flush=True)
if __name__=='__main__':
    for case in sys.argv[1:] or ['6831:retain','6831:drop','8288:retain','8288:drop']:
        index,label=case.split(':');run(int(index),label)
