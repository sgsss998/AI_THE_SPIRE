"""Compare the generated boss reward, card, wallet, and arrival at the unopened next-floor chest."""
from .source import HERE,files,CASES,chest,dead
from . import candidate
import sys
def compare(i,branch):
    src=HERE/f'INPUT_{i}.json';base=files.read(src);op=HERE/f'ORIGINAL_{i}_{branch}.json';real=files.read(op)
    e,s,f=dead.loot.replay(candidate,base['job'],base['inputs'][:-1]);f=dead.loot.step(s,f,base['inputs'][-1])
    ids=e._source._backend.CARD_IDS;hooks=files.read(HERE.parent/'registered_bandit_mask_loot'/'ORIGINAL_HOOKS.json')['relics'];checks=[]
    def chk(key,ref,actual):checks.append(dict(key=key,original=ref,observed=actual,same=ref==actual))
    for k,v in base['after_streams'].items():chk(k,list(map(int,real['generated'][k])) if isinstance(v,list) else real['generated'][k],v)
    for n,r in enumerate(real['rows']):
        v=f.state.vector;raw=e._raw.raw_base;chk('hp, gold and floor',[r[k] for k in ('hp','max_hp','gold','floor')],list(v[:4]))
        chk('relic counters',r['relics'],[[hooks[str(k)]['id'],n-1] for k,n in chest.relics(raw)])
        chk('deck',[c[:2] for c in r['deck']],[[ids[c-1],u] for c,u in chest.deck(raw)])
        chk('belt',[x[0] for x in r['belt']],[chest.POTIONS.get(x,'Potion Slot') for x in raw[17:17+int(raw[16])]])
        chk('keys',r['keys'],[bool(x) for x in raw[12:15]])
        page='BOSS_CHEST_ROOM' if r['screen']=='CHEST' else r['screen'];chk('page',page,f.page)
        if page!=f.page:break
        if page=='BOSS_CHEST_ROOM':
            chk('chest open', 'open' in r['options'],bool(f.supported_actions[110]))
            break
        options=[]
        if page=='COMBAT_REWARD':
            for j in range(322,706,6):
                kind,x,u,g,seen,on=v[j:j+6]
                if not kind or seen:continue
                if kind==4:options.append(['GOLD',int(x)])
                if kind==15:options.append(['CARD'])
            chk('menu',[[w['reward_type']]+([w['gold']] if w['reward_type']=='GOLD' else []) for w in r['rewards']],options)
        else:
            chk('cards',[c[:2] for c in r['cards']],[[ids[int(v[j+1])-1],int(v[j+2])] for j in range(322,706,6) if v[j]==1])
        cmd=r['cmd'];a=177 if cmd=='skip' else 171 if cmd=='proceed' else 110+int(cmd.split()[1])
        chk('claimed action '+str(a),True,bool(f.supported_actions[a]))
        if not f.supported_actions[a]:break
        f=dead.loot.step(s,f,a)
    first=next((r for r in checks if not r['same']),None);matched=first is None and n==len(real['rows'])-1
    files.write(HERE/f'PAIRED_{i}_{branch}.json',dict(index=i,branch=branch,signature=candidate.interface_signature().state_sha256,
                original_sha256=files.sha(op),matched=matched,first=first,checks=checks))
    print(i,branch,matched,first,flush=True)
if __name__=='__main__':
    for i in CASES:compare(i,sys.argv[1])
