from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump, RETAIL
from experiments.sa_calibration_round3.fresh.replay import model
from ..gremlin_leader.verify import at,step
from ..natural.run import read,write,replay,follow,HERE as NATURAL
from . import candidate
HERE=Path(__file__).resolve().parent


def run():
    rows=[]
    classes=('monsters.city.Byrd','monsters.city.Taskmaster','monsters.exordium.SlaverBlue','monsters.exordium.SlaverRed')
    source=dump(classes)
    for n,methods in source.items():
        death=methods['die()V'];assert 'AbstractMonster.die()V' in death[1]
        assert 'BYRD_DEATH' in ''.join(death) or 'playDeathSfx' in ''.join(death)
        assert len(death)<=7
    for tag in ('skip-elite-120','old-76','skip-fight-76'):
        q=read(NATURAL/'chest_paths'/f'{tag}.json');seed=q['seed'];line=q['actions']
        old=at(candidate.base,seed,line)[2];assert not any(old.supported_actions)
        e,s,f=at(candidate,seed,line);now=model(f,e);legal=now['supported'];assert legal and 170 in legal
        bindings=[]
        for j,m in enumerate(now['enemies']):
            options=[a for a in legal if (j+1)*10<=a<(j+2)*10]
            if m[1]==0:assert not options;continue
            if not options:continue
            a=options[0];el,sl,fl=at(candidate,seed,line);next_rows=model(step(sl,fl,a),el)['enemies']
            assert {j}=={k for k,item in enumerate(next_rows) if item[1]!=now['enemies'][k][1]}
            bindings.append(dict(action=a,index=j,after=next_rows))
        out=follow(seed,-120,0,flavor=34,edition=candidate,explicit_actions=line,defensive=True,commit_choices=True)
        out['independent_replay']=replay(out);write(HERE/(tag+'.json'),out)
        rows.append(dict(tag=tag,old_legal=0,now_legal=legal,enemies=now['enemies'],targets=bindings,
                         peak=out['peak'],end=out['end'],steps=len(out['actions'])))
        print(tag,len(legal),out['peak'],out['end']['hp'],out['reason'],flush=True)
    write(HERE/'RESULT.json',dict(retail=RETAIL,original_death={n:z['die()V'] for n,z in source.items()},cases=rows))
if __name__=='__main__':run()
