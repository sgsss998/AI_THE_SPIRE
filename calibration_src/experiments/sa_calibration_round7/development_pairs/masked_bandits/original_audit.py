from hashlib import sha256
from pathlib import Path
import gzip,json
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from .register import HERE
NATIVE=['BanditChild','BanditLeader','BanditBear']
def run():
    assert sha256(JAR.read_bytes()).hexdigest()==RETAIL
    cases=[]
    for path in sorted(HERE.glob('original-*.json.gz')):
        rows=json.load(gzip.open(path))['rows'];index=int(path.name.split('-')[1].split('.')[0]);poison='poison' in path.name
        out=[]
        for row in rows:
            g=row['snapshot']['game_state'];c=g['combat_state'];m=c['monsters']
            assert [a['id'] for a in m]==NATIVE
            out.append(dict(command=row['command'],hp=[a['current_hp'] for a in m],gone=[a['is_gone'] for a in m],
                powers=[[p['id'] for p in a['powers']] for a in m],turn=c['turn']))
        assert sum(out[0]['gone'])==0 and out[0]['hp'][index]==4
        assert out[1]['hp'][index]==0 and out[1]['gone'][index] and sum(out[1]['gone'])==1 and not out[1]['powers'][index]
        if poison:
            assert out[0]['powers'][index]==['Poison'] and out[1]['turn']==out[0]['turn']+1
        else:
            assert out[0]['command']==f'play 1 {index}' and out[1]['command']==f'play 1 {(index+1)%3}'
            assert out[1]['hp'][(index+1)%3]-out[2]['hp'][(index+1)%3]==6
            assert out[1]['hp'][(index+2)%3]==out[2]['hp'][(index+2)%3]
        assert out[-2]['command']==f'potion use 0 {(index+2)%3}' and out[-2]['hp'][(index+2)%3]-out[-1]['hp'][(index+2)%3]==20
        cases.append(dict(source=path.name,sha256=sha256(path.read_bytes()).hexdigest(),frames=out))
    assert len(cases)==5
    death=dump(('monsters.city.BanditBear#die','monsters.city.BanditPointy#deathReact','monsters.city.BanditLeader#deathReact'))
    steps={}
    for name,cls in death.items():
        lines=next(iter(cls.values()))
        calls=[l for l in lines if 'INVOKE' in l]
        if name.endswith('Bear'):assert any('AbstractMonster.deathReact' in l for l in calls)
        else:
            assert any('TalkAction.<init>' in l for l in calls)
            assert all(any(t in l for t in ('isDeadOrEscaped','TalkAction.<init>','addToBottom')) for l in calls)
        steps[name]=calls
    (HERE/'ORIGINAL.json').write_text(json.dumps(dict(retail=RETAIL,cases=cases,death_callbacks=steps),indent=2)+'\n')
    print('original:',len(cases),'original turns:',sum(len(c['frames'])-1 for c in cases))
if __name__=='__main__':run()
