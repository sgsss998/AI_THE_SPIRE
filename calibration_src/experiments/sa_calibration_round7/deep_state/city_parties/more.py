from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from experiments.sa_calibration_round3.fresh.replay import model
from ..gremlin_leader.verify import at,step
from ..natural.run import HERE as NATURAL,read,write,replay,follow
from . import more_city as ed
from ...cursed_tome import candidate as old
HERE=Path(__file__).resolve().parent


def run():
    z=dump(('monsters.city.Healer','monsters.city.Centurion','monsters.city.Byrd'))
    for cls in ('monsters.city.Healer','monsters.city.Byrd'):
        code=z[cls]['die()V'];assert any('AbstractMonster.die()V' in s for s in code)
        assert not any('addTo' in s or 'damage(' in s or 'applyPower' in s for s in code)
    assert any('AbstractMonster.isDying' in s for s in z['monsters.city.Centurion']['getMove(I)V'])
    rows=[]
    for seed in (5014834162515420337,5257878323317610457):
        q=read(NATURAL/f'cross_seeds/{seed}-52.json');line=q['actions']
        oe,_,o=at(old,seed,line);assert not any(o.supported_actions)
        e,s,f=at(ed,seed,line);before=model(f,e);legal=before['supported'];assert legal
        after=[]
        for i,m in enumerate(before['enemies']):
            actions=[a for a in legal if (i+1)*10<=a<(i+2)*10]
            if m[1]==0:assert not actions
            if actions:
                e,s,f=at(ed,seed,line);z=model(step(s,f,actions[0]),e)
                assert [j for j,(one,two) in enumerate(zip(before['enemies'],z['enemies'])) if one[1]!=two[1]]==[i]
                after.append(dict(a=actions[0],target=i,remaining=z['enemies']))
        out=follow(seed,-96,0,flavor=52,edition=ed,explicit_actions=line,commit_choices=True,defensive=True,boss_style=4)
        out['independent_replay']=replay(out);write(HERE/f'more-{seed}.json',out)
        rows.append(dict(seed=seed,original_inputs=len(line),old_legal=0,new_legal=legal,physical=before['enemies'],targets=after,
                         end=out['end'],peak=out['peak'],steps=len(out['actions'])))
        print(rows[-1]['seed'],out['peak'],out['reason'],out['end']['hp'],out['end']['scene'],flush=True)
    write(HERE/'MORE.json',dict(retail=RETAIL,original_files=['Healer.die','Byrd.die','Centurion.getMove'],cases=rows))
if __name__=='__main__':run()
