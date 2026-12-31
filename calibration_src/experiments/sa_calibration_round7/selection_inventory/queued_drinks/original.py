"""Compare the vanilla use method and its queued operation for every remaining physical-hand potion."""
from collections import Counter
from pathlib import Path
import json
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import JAR, RETAIL, dump
from ...shop_range.audit import POT
from ...campaign import write
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
def run():
    assert sha256(JAR.read_bytes()).hexdigest()==RETAIL
    subset=json.loads((HERE.parent/'BELT.json').read_text())
    groups=Counter(k for row in subset['rows'] for step in row['cases'] if not step['new_full'] for k in step['belt'] if k)
    source=json.loads((HERE.parents[1]/'shop_range/followup/ORIGINAL.json').read_text())['ordered']
    classes={POT[r['wire']]:r['cls'] for r in source};m=dump(tuple(classes[name] for name in groups));cases={}
    for name,count in groups.most_common():
        cls=classes[name];v=m[cls];use=v['use(Lcom/megacrit/cardcrawl/core/AbstractCreature;)V']
        def calls(token):return [line for line in use if token in line]
        cases[name]=dict(original_class=cls,appearances=count,method_sha256=sha256('\n'.join(use).encode()).hexdigest(),
                         custom_can_use='canUse()Z' in v,custom_can_discard='canDiscard()Z' in v,
                         allocation=calls(': NEW '),append=calls('.addToBot('),prepend=calls('.addToTop('),
                         direct_player_calls=[l for l in use if 'AbstractPlayer.' in l and 'INVOKE' in l],
                         bytecode=use)
    write(HERE/'ORIGINAL.json',dict(source=RETAIL,old_unverified=273,cases=cases))
    print([(k,z['appearances'],[x.split('.')[-1] for x in z['allocation'][:3]],len(z['append']),z['custom_can_use']) for k,z in cases.items()])
if __name__=='__main__':run()
