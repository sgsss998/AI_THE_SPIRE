from pathlib import Path
import json
from ..event_deck_selection import live
from . import source
PLANS={
    'bowl-gold-potion':(5965,['gold','potion','try0','card','drop0','bowl','leave']),
    'chest-key-first':(7039,['key','meal','leave']),
    'bowl-first-card':(5965,['card','take0','potion','gold','leave']),
    'chest-meal-key':(7039,['meal','try0','drop0','key','leave']),
    'bowl-second-card':(5965,['potion','card','try0','take1','leave']),
    'chest-shuriken-first':(7039,['shuriken','meal','leave']),
    'bowl-last-card':(5965,['card','back','gold','card','take2','leave']),
    'chest-meal-shuriken':(7039,['try1','drop1','meal','shuriken','leave']),
    'bowl-pass':(5965,['leave']),'chest-pass':(7039,['leave']),
}
def run(label):
    index,actions=PLANS[label];case=source.campaign.read(source.HERE/f'CASE_{index}.json')
    path=source.HERE/f'RETAIL_{label}.json';src=source.HERE/'RecoveredOffer.java';peer=source.HERE/'peer.py'
    if path.exists():
        old=source.campaign.read(path)
        assert old['fixture_sources'][src.name]==source.campaign.sha(src) and old['peer']==source.campaign.sha(peer)
        return
    cfg={k:case[k] for k in ('stats','keys','deck','belt','reward_potion')};cfg.update(held=case['relic_classes'],seed=str(case['job']['seed']),choices=actions,cards=case['actual_cards'])
    if index==7039:
        chest=source.campaign.read(source.HERE/'CHEST_POSITION.json')
        cfg.update(chest={**chest,'tier':chest['tier']+'_RELIC'},held=[[source.relic_class(k),n] for k,n in case['previous_relics']])
    else:cfg.update(gold=next(r[1] for r in case['offers'] if r[0]==4))
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.recovered='+str(root/'start')]
    out=live.run(case['job']['seed'],'followup-'+label,[src],peer,prepare)
    out.update(case=source.campaign.sha(source.HERE/f'CASE_{index}.json'),physical_start=case['packet'],plan=actions,peer=source.campaign.sha(peer))
    assert len(out['rows'])==1+len(actions)
    source.campaign.write(path,out);print(label,len(out['rows']),[(r['screen'],r['options']) for r in out['rows'][:2]],flush=True)
if __name__=='__main__':
    import sys
    for label in sys.argv[1:] or PLANS:run(label)
