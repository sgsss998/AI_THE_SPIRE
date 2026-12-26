from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ..endgame_search.tournament import HERE as SEARCH,at,read,step,write
from ...episode import option_row
from . import candidate
from .session import target,ordinary

HERE=Path(__file__).resolve().parent
def run():
    names=('cards.green.Strike_Green','powers.CorpseExplosionPower','monsters.beyond.Darkling')
    java=dump(names)
    assert any('DamageAllEnemiesAction' in z for z in java[names[1]]['onDeath()V'])
    assert any('maxHealth' in z for z in java[names[1]]['onDeath()V'])
    assert any('onDeath()V' in z for z in next(v for k,v in java[names[2]].items() if k.startswith('damage(')))
    seen=[]
    for name,options in (('champ-event37-112',(0,2)),('champ-smith-125',(1,0)),('health-f36-event-left-113',(2,1))):
        q=read(SEARCH/'health'/(name+'.json'))
        if name=='health-f36-event-left-113':
            from ..hourglass_shapes import candidate as ed
        else:ed=candidate
        e,s,f=at(ed,q['seed'],q['actions'][:-1]);a=q['actions'][-1];v=f.state.vector
        if name!='health-f36-event-left-113':
            assert target(f,a,e._source._backend)==1 and target(f,a-10,e._source._backend) is None
        else:assert target(f,a,e._source._backend) is None
        f=step(s,f,a);assert f.page=='COMBAT_REWARD';v=f.state.vector
        monetary=option_row(v,110);assert monetary[0]==4;f=step(s,f,110)
        assert f.state.vector[2]==v[2]+monetary[1]
        # Remove the physically offered Sozu potion if this result contains one.
        if option_row(f.state.vector,110)[0]==3:
            belt=f.state.vector[17:22];f=step(s,f,110);assert f.state.vector[17:22]==belt
        cards=[]
        for chosen in options:
            f=step(s,f,110);r=option_row(f.state.vector,110+chosen);assert r[0]==1
            cards.append((r[1],r[2]));f=step(s,f,110+chosen)
        assert ordinary.room.game.deck(f.state.vector)==ordinary.room.game.deck(v)+tuple(cards)
        f=step(s,f,171);assert f.state.vector[6]==5
        seen.append(dict(source=name,action=a,prefix=len(q['actions']),gold=monetary[1],cards=cards,hp=f.state.vector[0]))
    write(HERE/'RESULT.json',dict(retail=RETAIL,receipt=seen))
if __name__=='__main__':run()
