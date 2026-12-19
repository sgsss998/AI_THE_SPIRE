"""Match every real boss reward button through the next floor, including purse with zero actual gold gain."""
import sys
from . import candidate
from .source import HERE,files
from ..registered_elite_generation import source as base

def run(branch):
    path=HERE/f'ORIGINAL_5965_{branch}.json';o=files.read(path);d=files.read(HERE/'INPUT_5965.json')
    engine,s,f=base.loot.replay(candidate,d['job'],d['inputs'][:-1]);f=base.loot.step(s,f,d['inputs'][-1])
    names=engine._source._backend.CARD_IDS;lookup=base.chest.core_pools()[0];checks=[]
    def check(what,real,got):checks.append(dict(label=what,original=real,observed=got,equal=real==got))
    for k in ('treasure','potion','card','rarity','potion_chance'):
        v=o['generated'][k];check('generation '+k,[int(x) for x in v] if isinstance(v,list) else v,d['post_streams'][k])
    for n,r in enumerate(o['rows']):
        v=f.state.vector;raw=engine._raw.raw_base
        check('income, health, floor',[r['hp'],r['max_hp'],r['gold'],r['floor']],list(v[:4]))
        check('permanent card identity by position',[x[:2] for x in r['deck']],[[names[k-1],u] for k,u in base.chest.deck(v)])
        check('relic identities and counters',r['relics'],[[lookup[base.chest.REL[k]],n-1] for k,n in base.chest.relics(v)])
        check('potion belt',[p[0] for p in r['belt']],[base.chest.POTIONS.get(k,'Potion Slot') for k in v[17:17+int(v[16])]])
        expected='BOSS_CHEST_ROOM' if r['screen']=='CHEST' else r['screen']
        check('actual game page',expected,f.page)
        if expected!=f.page:break
        if expected=='BOSS_CHEST_ROOM':
            check('boss treasure room position',[17,3,8],[raw[3],raw[6],raw[8]])
        elif expected=='COMBAT_REWARD':
            observed=[]
            for t in range(322,706,6):
                k,x,u,b,seen,on=v[t:t+6]
                if k and not seen:observed.append(['GOLD',int(x)] if k==4 else ['CARD'] if k==15 else [int(k),int(x)])
            check('complete physical menu',[['GOLD',x['gold']] if x['reward_type']=='GOLD' else [x['reward_type']] for x in r['rewards']],observed)
        elif expected=='CARD_REWARD':
            offered=[[names[int(v[t+1])-1],int(v[t+2])] for t in range(322,706,6) if v[t]==1 and not v[t+4]]
            check('three physical card alternatives',[x[:2] for x in r['cards']],offered)
            check('Bowl as separate option',r['bowl'],any(v[t]==14 for t in range(322,706,6)))
        rights=r['commands'];wanted=set()
        if 'choose' in rights:wanted.update(range(110,110+len(r['options'])))
        if 'proceed' in rights:wanted.add(171)
        if 'skip' in rights:wanted.add(177)
        check('legal action set',sorted(wanted),[j for j,enabled in enumerate(f.supported_actions) if enabled])
        check('incomplete controls',[],list(f.action_gaps))
        if n==len(o['rows'])-1:break
        cmd=r['cmd'];aid=(110+int(cmd.split()[1]) if cmd.startswith('choose ') else {'skip':177,'proceed':171}[cmd])
        check('action enabled '+str(aid),True,bool(f.supported_actions[aid]))
        if not f.supported_actions[aid]:break
        f=base.loot.step(s,f,aid)
    first=next((u for u in checks if not u['equal']),None)
    files.write(HERE/f'PAIRED_5965_{branch}.json',dict(index=5965,input=files.sha(path),signature=candidate.interface_signature().state_sha256,
         matched=first is None and n==len(o['rows'])-1,first=first,checks=checks))
    print(branch,first or 'matched',flush=True)
if __name__=='__main__':
    for x in sys.argv[1:]:run(x)
