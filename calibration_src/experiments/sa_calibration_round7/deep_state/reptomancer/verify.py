from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from . import candidate
from .session import family,REPTILE

HERE=Path(__file__).resolve().parent
DAGGER=family.MONSTERS['DAGGER']+1
rows=family.r3.ordinary.rows

def run():
    q=read(SEARCH/'health/after-retained-dagger.json');seed=q['seed'];prefix=q['actions'][:844]
    classes=('helpers.MonsterHelper','actions.common.SpawnMonsterAction','monsters.beyond.SnakeDagger')
    code=dump(classes)
    setup=next(lines for k,lines in code[classes[0]].items() if k.startswith('getEncounter('))
    assert [(op.split(':')[0],op.split('.')[-1]) for op in setup if op.startswith(('3204: NEW','3224: NEW','3234: NEW'))]==[('3204','SnakeDagger'),('3224','Reptomancer'),('3234','SnakeDagger')]
    assert sum('AbstractMonster.drawX:F' in z for z in code[classes[1]]['update()V'])>=2
    assert any('LoseHPAction' in z for z in code[classes[2]]['takeTurn()V'])
    checks=[]
    for a in (13,23,33,14,24,34,170):
        e,s,f=at(candidate,seed,prefix);v=f.state.vector;opening=rows(v)
        assert [z[0] for z in opening]==[DAGGER,REPTILE,DAGGER,0,0] and [z[1] for z in opening]==[19,191,17,0,0]
        assert v[1770]==3 and s.real_action_mask(frame_id=f.frame_id)==f.supported_actions
        g=step(s,f,a);new=rows(g.state.vector);target=a//10-1
        if a==170:
            assert [z[0] for z in new]==[DAGGER,DAGGER,REPTILE,DAGGER,DAGGER] and [z[1] for z in new]==[20,16,188,21,14]
        elif a%10==3:
            index=family.STATUS['WEAK']
            assert [j for j in range(3) if new[j][index]>opening[j][index]]==[target]
        else:
            assert [j for j in range(3) if new[j][1]<opening[j][1]]==[target]
        checks.append(dict(action=a,after_hp=[z[1] for z in new],physical_target=target if a!=170 else None))
    e,s,f=at(candidate,seed,q['actions'][:851]);z=rows(f.state.vector)
    assert [r[1:3] for r in z]==[(16,22),(188,194),(20,23),(21,24),(0,20)] and z[4][4:7]==(1,0,0)
    assert f.state.vector[1770]==5 and all(not f.supported_actions[a] for a in range(50,60))
    f=step(s,f,q['actions'][851]);assert rows(f.state.vector)[4]==z[4]
    e,s,f=at(candidate,seed,q['actions']);assert f.action_gaps==('reptomancer_original_positions_unverified',) and not any(f.supported_actions)
    write(HERE/'RESULT.json',dict(seed=seed,retail=RETAIL,opening=len(prefix),checks=checks,replaced_right_dagger=z[4][:10],seven_position_stop=len(q['actions'])))
if __name__=='__main__':run()
