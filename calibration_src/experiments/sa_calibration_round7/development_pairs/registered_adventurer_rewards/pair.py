"""Compare the actual search, ambush, rewards and assets for every original button press after victory."""
import sys
from . import candidate
from .source import HERE,CASES,files,loot,chest

def run(i,branch):
    path=HERE/f'ORIGINAL_{i}_{branch}.json';original=files.read(path);d=files.read(HERE/f'INPUT_{i}.json')
    e,s,f=loot.replay(candidate,d['job'],d['inputs'][:-1]);f=loot.step(s,f,d['inputs'][-1])
    hooks=files.read(HERE.parent/'registered_bandit_mask_loot'/'ORIGINAL_HOOKS.json')['relics'];names=e._source._backend.CARD_IDS
    checks=[]
    def check(tag,ref,observed):checks.append(dict(stage=tag,original=ref,candidate=observed,matched=ref==observed))
    gen=original['generated']
    streams=d.get('after_streams') or d['post']['streams']
    for name,value in streams.items():check('generated '+name,[int(x) for x in gen[name]] if isinstance(value,list) else gen[name],value)
    for ordinal,row in enumerate(original['rows']):
        v=f.state.vector
        check('screen',row['screen'],f.page)
        if row['screen']!=f.page:break
        check('health',[row['hp'],row['max_hp']],list(v[:2]));check('gold',row['gold'],v[2])
        check('relics',row['relics'],[[hooks[str(k)]['id'],n-1] for k,n in chest.relics(v)])
        check('belt',[p[0] for p in row['belt']],[chest.POTIONS.get(k,'Potion Slot') for k in v[17:17+int(v[16])]])
        check('deck',[c[:2] for c in row['deck']],[[names[k-1],u] for k,u in chest.deck(v)])
        actual=[];exp=[]
        if f.page=='COMBAT_REWARD':
            for k in range(322,706,6):
                kind,item,up,group,seen,valid=v[k:k+6]
                if seen or not kind:continue
                if kind==2:actual.append(['RELIC',hooks[str(int(item))]['id']])
                if kind==3:actual.append(['POTION',chest.POTIONS[int(item)]])
                if kind==4:actual.append(['STOLEN_GOLD' if up==1 else 'GOLD',int(item)])
                if kind==15:actual.append(['CARD'])
            for r in row['rewards']:
                tag=r['reward_type']
                exp.append([tag]+([r['gold']] if tag in ('GOLD','STOLEN_GOLD') else [r['relic']['id']] if tag=='RELIC' else [r['potion']['id']] if tag=='POTION' else []))
        else:
            exp=[r[:2] for r in row['cards']]+([['bowl']] if row['bowl'] else [])
            for j in range(322,706,6):
                if v[j]==1:actual.append([names[int(v[j+1])-1],int(v[j+2])])
                if v[j]==14:actual.append(['bowl'])
        check('ordered options',exp,actual)
        if ordinal==len(original['rows'])-1:break
        cmd=row['cmd'];a=177 if cmd=='skip' else 110+int(cmd.split()[1]);check('available '+str(a),True,bool(f.supported_actions[a]))
        if not f.supported_actions[a]:break
        f=loot.step(s,f,a)
    first=next((r for r in checks if not r['matched']),None)
    out=dict(index=i,branch=branch,signature=candidate.interface_signature().state_sha256,original_sha256=files.sha(path),
             matched=first is None and ordinal==len(original['rows'])-1,first=first,checks=checks)
    files.write(HERE/f'PAIRED_{i}_{branch}.json',out);print(i,branch,out['matched'],first,flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[2:]):run(i,sys.argv[1])
