"""Compare original Red Mask, purse and card menus, acquired objects, currencies, RNG and all choices."""
import sys
from . import candidate
from .source import HERE,files,elite
def run(mode):
    p=HERE/f'ORIGINAL_4303_{mode}.json';o=files.read(p);d=files.read(HERE/'INPUT_4303.json')
    e,s,f=elite.loot.replay(candidate,d['job'],d['inputs'][:-1]);f=elite.loot.step(s,f,d['inputs'][-1])
    ids=e._source._backend.CARD_IDS;relic=elite.chest.core_pools()[0];checks=[]
    def check(label,original,observed):checks.append(dict(label=label,original=original,observed=observed,equal=original==observed))
    for k in ('misc','card','potion','rarity','potion_chance'):
        val=o['generated'][k];check('generated '+k,[int(j) for j in val] if isinstance(val,list) else val,d['post_streams'][k])
    for n,r in enumerate(o['rows']):
        v=f.state.vector
        check('page',r['screen'],f.page)
        if r['screen']!=f.page:break
        check('health, coins and floor',[r['hp'],r['max_hp'],r['gold'],r['floor']],list(v[:4]))
        check('permanent deck',[c[:2] for c in r['deck']],[[ids[k-1],u] for k,u in elite.chest.deck(v)])
        check('relics with counters',r['relics'],[[relic[elite.chest.REL[k]],a-1] for k,a in elite.chest.relics(v)])
        check('keys',r['keys'],[bool(w) for w in v[12:15]])
        check('belt',[b[0] for b in r['belt']],[elite.chest.POTIONS.get(k,'Potion Slot') for k in v[17:17+int(v[16])]])
        if f.page=='COMBAT_REWARD':
            got=[]
            for pos in range(322,706,6):
                k,x,u,b,seen,on=v[pos:pos+6]
                if not k or seen:continue
                got.append(['RELIC',relic[elite.chest.REL[int(x)]]] if k==2 else ['GOLD',int(x)] if k==4 else ['CARD'] if k==15 else [int(k),int(x)])
            want=[[k['reward_type']]+([k['relic']['id']] if k['reward_type']=='RELIC' else [k['gold']] if k['reward_type']=='GOLD' else []) for k in r['rewards']]
            check('physical menu',want,got)
        else:
            check('card rows',[c[:2] for c in r['cards']],[[ids[int(v[pos+1])-1],int(v[pos+2])] for pos in range(322,706,6) if v[pos]==1 and not v[pos+4]])
        rights=r['commands'];a=set()
        if 'choose' in rights:a.update(range(110,110+len(r['options'])))
        if 'proceed' in rights:a.add(171)
        if 'skip' in rights:a.add(177)
        check('all legal buttons',sorted(a),[j for j,on in enumerate(f.supported_actions) if on])
        check('unresolved actions',[],list(f.action_gaps))
        if n==len(o['rows'])-1:break
        cmd=r['cmd'];aid=177 if cmd=='skip' else 110+int(cmd.split()[1])
        if not f.supported_actions[aid]:break
        f=elite.loot.step(s,f,aid)
    first=next((c for c in checks if not c['equal']),None)
    files.write(HERE/f'PAIRED_4303_{mode}.json',dict(index=4303,input=files.sha(p),signature=candidate.interface_signature().state_sha256,
        matched=first is None and n==len(o['rows'])-1,first=first,checks=checks))
    print(mode,first or 'passed',flush=True)
if __name__=='__main__':
    for mode in sys.argv[1:]:run(mode)
