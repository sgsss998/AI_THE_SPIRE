from experiments.sa_calibration_round3.fresh.replay import model
from experiments.ordinary_reward_hooks193.audit import dump
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from . import shapes_build as ed,original
HERE=original.HERE

def run():
    q=read(SEARCH/'route-7311000000000000003.json');seed=q['seed'];line=q['actions']
    e,s,f=at(ed,seed,line);base=model(f,e);assert base['enemies'][2][1]==0 and f.state.vector[1102]==1
    assert 10 in base['supported'] and 20 in base['supported'] and not any(30<=a<40 for a in base['supported'])
    targets=[]
    for a in (10,20):
        e,s,f=at(ed,seed,line);g=step(s,f,a);i=a//10-1
        changed=[j for j in range(3) if f.state.vector[993+52*j:1045+52*j]!=g.state.vector[993+52*j:1045+52*j]]
        assert changed==[i]
        off=993+52*i+23
        assert g.state.vector[off]>f.state.vector[off]
        targets.append(dict(action=a,card=base['hand'][a%10],side=i,prior_weak=f.state.vector[off],after_weak=g.state.vector[off]))
    e,s,f=at(ed,seed,line);revives=[]
    for j in range(4):
        f=step(s,f,170);state=model(f,e);revives.append(dict(hp=[x[1] for x in state['enemies']],target_mask=state['supported']))
        if f.state.vector[1098]>0:
            assert f.state.vector[1098]==28 and f.state.vector[1102]==0 and f.state.vector[1103]==1
            break
    assert revives[-1]['hp'][2]==28
    shape=read(HERE/'continued-90.json');e,s,f=at(ed,seed,shape['actions']);shapes=model(f,e)
    assert not any(20<=a<30 for a in shapes['supported']) and all(any(j*10<=a<j*10+10 for a in shapes['supported']) for j in (1,3,4))
    poisoned=read(HERE/'shapes-90.json');e,s,f=at(ed,seed,poisoned['actions']);survivors=model(f,e)
    assert survivors['supported'] and not any(20<=a<40 for a in survivors['supported'])
    data=dump(('monsters.beyond.Exploder','powers.ExplosivePower'))
    assert 'die()V' not in data['monsters.beyond.Exploder'] and 'onDeath()V' not in data['powers.ExplosivePower']
    assert any('SuicideAction' in s for s in data['powers.ExplosivePower']['duringTurn()V'])
    original.run()
    write(HERE/'RESULT.json',dict(seed=seed,source='endgame_search/route-7311000000000000003.json',full_prefix=len(line),
          waiting=base['enemies'],targets=targets,revival=revives,shape_after_card=shapes['supported'],shape_after_poison=survivors['supported'],
          retail=read(HERE/'RETAIL.json')))
    print('Two targets and real revival, early Shape death by card and poison verified',flush=True)
if __name__=='__main__':run()
