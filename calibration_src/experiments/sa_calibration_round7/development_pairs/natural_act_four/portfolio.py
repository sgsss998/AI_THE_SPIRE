"""Rank real Pandora openings for directed coverage; no save or card modification."""
from pathlib import Path
from collections import Counter
import json,sys
HERE=Path(__file__).resolve().parent
def valuation(xs):
    c=Counter(xs)
    poison=c['Bouncing Flask']+c['Corpse Explosion']+c['Noxious Fumes']+0.6*c['Deadly Poison']+.35*c['Poisoned Stab']+.75*c['Crippling Cloud']
    intangible=c['Wraith Form'];front=c['Glass Knife']+c['Die Die Die']+.6*c['Predator']+.45*c['Backstab']+.45*c['Dash']
    draw=c['Adrenaline']+.5*c['Backflip']+.65*c['Calculated Gamble']+.45*c['Acrobatics']
    defense=c['Leg Sweep']+.65*c['Piercing Wail']+.5*c['Malaise']+.6*c['Footwork']+.45*c['After Image']
    cond=c['Catalyst']+.45*c['Burst']*min(c['Catalyst'],1)
    return (min(poison,2)*5+min(cond,2)*4+min(intangible,2)*6+min(draw,2)*2+min(front,2)*2+min(defense,2)*2
            +min(poison,1)*min(c['Catalyst'],1)*3+min(intangible,1)*min(poison,1)*2)
def run(path):
    rows=[]
    for line in path.read_text().splitlines():
        seed,*deck=line.split('\t')
        if len(deck)!=13:continue
        rows.append((valuation(deck),int(seed),deck))
    rows.sort(reverse=True)
    q=[dict(seed=s,score=n,deck=d) for n,s,d in rows[:24]];(HERE/'SCOUT.json').write_text(json.dumps(dict(first=991023000,count=1000000,boxed=len(rows),top=q),indent=2)+'\n')
    for x in q[:6]:print(x['score'],x['seed'],', '.join(x['deck'][3:]))
if __name__=='__main__':run(Path(sys.argv[1]))
