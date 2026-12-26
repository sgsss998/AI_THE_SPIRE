"""Retain original card identities while selecting three different positions for an upgrade."""
import json
from . import source
from ..event_deck_selection import live
from ... import campaign

HERE=source.HERE
def run(pick):
    record=campaign.read(HERE/'SOURCE.json')
    case=record['before']
    relics=campaign.read(HERE.parent/'registered_bandit_mask_loot/ORIGINAL_HOOKS.json')['relics']
    classes={r['id']:r['cls'] for r in relics.values()}
    assert not any(case['belt']) and all(not misc and not bottle for _,_,misc,bottle in case['master'])
    cfg=dict(seed=str(record['job']['seed']),stats=case['stats'],keys=case['keys'],belt=case['belt'],
             held=[[classes[k],v+1] for k,v in case['held']],deck=[c[:2] for c in case['master']],
             refs=[0]*3,rng=list(map(str,case['rng'])),event='shrines.AccursedBlacksmith',final_count=len(case['master']),
             script=['option0','slot0','undo',f'slot{pick}','confirm'])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan')]
    fixture=HERE.parent/'event_deck_selection'
    out=live.run(record['job']['seed'],f'A20-original-forge-{pick}',[fixture/'EventPosition.java'],fixture/'peer.py',prepare)
    rows=out['rows'];assert [r['target'] for r in rows[:-1]]==cfg['script']
    assert all(r['shown']==rows[1]['shown'] for r in (rows[1],rows[3])) and len(rows[1]['shown'])==27
    selected=rows[3]['chosen_position'];deck=rows[0]['deck'];after=rows[-1]['deck']
    assert [x[0] for x in deck]==[x[0] for x in after]
    assert all(b[:2]==c[:2] and c[2]==b[2]+int(i==selected) for i,(b,c) in enumerate(zip(deck,after,strict=True)))
    assert (rows[-1]['hp'],rows[-1]['max_hp'],rows[-1]['gold'])==tuple(case['stats'][:3])
    out.pop('last',None)
    out.update(source_case=campaign.sha(HERE/'SOURCE.json'),selected_position=selected,pick=pick)
    campaign.write(HERE/f'ORIGINAL_{pick}.json',out)
    print(pick,selected,after[selected][1:],flush=True)
if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]):run(i)
