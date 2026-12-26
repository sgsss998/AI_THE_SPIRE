"""Index the original RNG consumers and the death/respawn hooks for this exact encounter."""
import hashlib,zipfile
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from .position import HERE,campaign

def run():
    with zipfile.ZipFile(JAR) as z:
        stem='com/megacrit/cardcrawl/'
        names=[n[len(stem):-6].replace('/','.') for n in z.namelist() if n.startswith(stem) and n.endswith('.class') and b'getRandomMonster' in z.read(n)]
    gremlins=tuple('monsters.exordium.'+n for n in ('GremlinThief','GremlinFat','GremlinWarrior','GremlinWizard','GremlinTsundere'))
    classes=set(names)|set(gremlins)|{'monsters.city.GremlinLeader','monsters.beyond.Darkling','monsters.AbstractMonster','actions.common.DamageAllEnemiesAction','actions.unique.SummonGremlinAction'}
    calls=[];methods={}
    ordered=sorted(classes);bodies={}
    for group in range(0,len(ordered),12):bodies.update(dump(tuple(ordered[group:group+12])))
    for cl,body in bodies.items():
        methods[cl]=list(body)
        for method,code in body.items():
            for i,line in enumerate(code):
                if 'MonsterGroup.getRandomMonster(' in line:
                    calls.append(dict(owner=cl,method=method,call=code[max(0,i-5):i+1]))
    unfiltered=[]
    for c in calls:
        if c['owner']=='monsters.MonsterGroup':continue
        text=c['call'];d=text[-1].split('getRandomMonster(')[-1].split(')')[0]
        if not d or not any('ICONST_1' in x for x in text[-4:-1]):unfiltered.append(c)
    evidence={k:[m for m in methods[k] if m.startswith(('die(','damage(','getMove(','takeTurn(','onDeath('))] for k in (*gremlins,'monsters.city.GremlinLeader','monsters.beyond.Darkling')}
    hooks={k:bodies[k]['die()V'] for k in gremlins}
    for name,code in hooks.items():
        assert all('AbstractMonster.die()' in l or 'playDeathSfx()' in l for l in code if 'INVOKE' in l)
        assert not any('PUTFIELD' in l or 'NEW ' in l for l in code)
    summary=dict(original_sha256=RETAIL,original_classes=len(classes),consumer_count=len(calls),undetermined_or_unfiltered=unfiltered,
        encounter_methods=evidence,gremlin_death_bytecode=hooks,selectors=calls,queue_relevant_sources={})
    for cl,method in [('actions.unique.SummonGremlinAction','getSmartPosition'),('actions.unique.SummonGremlinAction','update'),
                      ('monsters.city.GremlinLeader','takeTurn'),('actions.common.DamageAllEnemiesAction','update'),('monsters.MonsterGroup','getRandomMonster')]:
        summary['queue_relevant_sources'][cl+'.'+method]={k:hashlib.sha256('\n'.join(v).encode()).hexdigest() for k,v in dump((cl,))[cl].items() if k.startswith(method+'(')}
    campaign.write(HERE/'RULES.json',summary);print('candidates for unfiltered targeting',[(q['owner'],q['method'].split('(')[0]) for q in unfiltered])
if __name__=='__main__':run()
