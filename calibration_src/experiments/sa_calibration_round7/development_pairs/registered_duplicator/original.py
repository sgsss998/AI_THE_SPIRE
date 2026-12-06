"""Restore the same Duplicator, then ask the original game to process the selected occurrence."""
import argparse
import json
from ..event_deck_selection import live
from .source import HERE,FILES

def run(index,position):
    src=HERE/f'SOURCE_{index}.json';record=FILES.read(src);q=record['before']
    classes={v['id']:v['cls'] for v in FILES.read(HERE.parent/'registered_bandit_mask_loot/ORIGINAL_HOOKS.json')['relics'].values()}
    cfg=dict(seed=str(record['job']['seed']),stats=q['stats'],keys=q['keys'],belt=q['belt'],
             held=[[classes[k],n+1] for k,n in q['held']],deck=[c[:2] for c in q['master']],
             refs=record.get('bottle_refs',[0,0,0]),rng=list(map(str,q['rng'])),event='shrines.Duplicator',position=position)
    assert not any(c[2] for c in q['master'])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan')]
    label='skip' if position is None else str(position)
    result=live.run(record['job']['seed'],f'duplicator-{index}-{label}',[HERE.parent/'event_deck_selection/EventPosition.java'],HERE/'peer.py',prepare)
    result.update(input=FILES.sha(src),position=position,recorder=FILES.sha(HERE/'peer.py'))
    rows=[r['state'] for r in result['rows']];a,b=rows[0],rows[-1]
    assert a['stats']==q['stats'][:5] and a['held']==q['held'] and [c[:2] for c in a['deck']]==cfg['deck']
    assert b['screen']=='MAP'
    if position is None:assert a['deck']==b['deck']
    else:
        assert b['deck'][:-1]==a['deck'] and b['deck'][-1][:2]==a['deck'][position][:2]
        assert b['deck'][-1][2] not in {c[2] for c in a['deck']}
    FILES.write(HERE/f'RETAIL_{index}_{label}.json',result)
    print(index,position,[(r['state']['screen'],r['command'],r['state']['confirm']) for r in result['rows']])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('index',type=int);parser.add_argument('position')
    args=parser.parse_args();run(args.index,None if args.position=='skip' else int(args.position))
