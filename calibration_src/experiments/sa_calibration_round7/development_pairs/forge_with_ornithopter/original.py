import json
import sys
from .source import HERE,campaign
from ..event_deck_selection import live
from ..fixed_hand_bottles import original as old

TESTS={
    'drink_first_strike':['potion use 0','choose 0','confirm'],
    'drink_second_strike':['potion use 0','choose 2','confirm'],
    'pick_third_strike_drink':['choose 3','potion use 0','confirm'],
    'pick_doubt_drink':['choose 1','potion use 0','confirm'],
    'drop_first_then_defend':['potion discard 0','choose 5','confirm'],
    'pick_masterful_then_drop':['choose 4','potion discard 0','confirm'],
    'keep_choose_defend':['choose 5','confirm'],
}
def run(label):
    pos=campaign.read(HERE/'SOURCE.json')['rows'][0]
    cfg=dict(seed=pos['seed'],task='DISCARD',floor=5,position=pos,script=['play 6 0',*TESTS[label],'stop'],expected_intent=pos['original_intent_damage'])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.fixedhand='+str(root)]
    sources=[HERE/'PickerPosition.java']
    if pos['exhaust']:sources.append(old.HERE/'OpeningExhaustPile.java')
    out=live.run(pos['seed'],'forge-toy-'+label,sources,old.HERE/'peer.py',prepare)
    campaign.write(HERE/(label+'.json'),dict(label=label,script=cfg['script'],**out))
    print(label,[(r['object_state']['hp'],r['object_state']['queue'],[(z[1],z[2],z[3]) for z in r['object_state']['hand']]) for r in out['rows']],flush=True)
if __name__=='__main__':
    for label in sys.argv[1:] or TESTS:
        if not (HERE/(label+'.json')).exists():run(label)
