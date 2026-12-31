"""Replay original claims through the trainable actions and compare displayed choices and persistent assets."""
import sys
from . import candidate
from .source import HERE,files,loot,chest

def run(i,branch):
    ref=HERE/f'ORIGINAL_{i}_{branch}.json';orig=files.read(ref);data=files.read(HERE/f'INPUT_{i}.json')
    e,s,f=loot.replay(candidate,data['job'],data['inputs'][:-1]);f=loot.step(s,f,data['inputs'][-1])
    names=e._source._backend.CARD_IDS;ids=chest.core_pools()[0];checks=[]
    def check(stage,want,got):
        checks.append(dict(stage=stage,want=want,got=got,equal=want==got))
    end=orig['generated']
    for k,v in data['post_streams'].items():
        check('post_victory_'+k,v,[int(x) for x in end[k]] if isinstance(v,list) else end[k])
    for n,r in enumerate(orig['rows']):
        v=f.state.vector;check('page '+str(n),r['screen'],f.page)
        if 'actual_green_key' in r:check('actual green key held',r['actual_green_key'],bool(v[13]))
        if f.page!=r['screen']:break
        check('hp', [r['hp'],r['max_hp']], list(v[:2]));check('gold',r['gold'],v[2])
        check('relics',r['relics'],[[ids[chest.REL[k]],c-1] for k,c in chest.relics(v)])
        check('deck',[c[:2] for c in r['deck']],[[names[k-1],u] for k,u in chest.deck(v)])
        check('belt',[p[0] for p in r['belt']],[chest.POTIONS.get(k,'Potion Slot') for k in v[17:17+int(v[16])]])
        if f.page=='COMBAT_REWARD':
            observed=[]
            for j in range(322,706,6):
                k,x,u,g,seen,on=v[j:j+6]
                if not k or seen:continue
                if k==2:observed.append(['RELIC',ids[chest.REL[int(x)]]])
                elif k==3:observed.append(['POTION',chest.POTIONS[int(x)]])
                elif k==4:observed.append(['GOLD',int(x)])
                elif k in (5,15):observed.append([('EMERALD_KEY' if k==5 else 'CARD')])
            real=[[a['reward_type']]+([a['gold']] if a['reward_type']=='GOLD' else [a['relic']['id']] if a['reward_type']=='RELIC'
                  else [a['potion']['id']] if a['reward_type']=='POTION' else []) for a in r['rewards']]
            check('displayed menu',real,observed)
        else:
            check('displayed cards',[c[:2] for c in r['cards']],[[names[int(v[j+1])-1],int(v[j+2])] for j in range(322,706,6) if v[j]==1])
        if n==len(orig['rows'])-1:break
        cmd=r['cmd'];aid=177 if cmd=='skip' else 110+int(cmd.split()[1])
        check('action '+str(aid),True,bool(f.supported_actions[aid]))
        if not f.supported_actions[aid]:break
        f=loot.step(s,f,aid)
    first=next((c for c in checks if not c['equal']),None)
    result=dict(index=i,branch=branch,signature=candidate.interface_signature().state_sha256,original=files.sha(ref),
                ended_on_record=n==len(orig['rows'])-1,matched=first is None and n==len(orig['rows'])-1,
                first=first,checks=checks)
    files.write(HERE/f'PAIRED_{i}_{branch}.json',result)
    print(i,branch,result['matched'],first,flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[2:]):run(i,sys.argv[1])
