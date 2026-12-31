from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ...event_results.session import deck
from ...episode import option_row
from . import candidate
from .session import last

HERE=Path(__file__).resolve().parent

def run():
    src=read(SEARCH/'health/champ-f38-113.json');assert not src['end']['legal']
    names=('monsters.beyond.Darkling','powers.CorpseExplosionPower','relics.Sozu','relics.PrayerWheel')
    java=dump(names)
    assert any('AbstractPower.onDeath()V' in x for x in java[names[0]]['damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V'])
    assert any('maxHealth' in x for x in java[names[1]]['onDeath()V'])
    cases=[]
    for first,second in ((0,1),(1,2),(2,0)):
        e,s,f=at(candidate,src['seed'],src['actions'][:-1]);v=f.state.vector;rows=last.family.r3.ordinary.rows(v)
        assert [(r[1],r[last.family.STATUS['POISON']],r[last.family.STATUS['CORPSE_EXPLOSION']]) for r in rows[:3]]==[(9,9,1),(38,2,0),(29,8,0)]
        assert rows[0][2]==59 and v[12:15]==(1,1,1)
        f=step(s,f,170);m=f.state.vector
        assert f.page=='COMBAT_REWARD' and [i for i,b in enumerate(f.supported_actions) if b]==[110,111,112,113,171]
        f=step(s,f,110);assert f.state.vector[2]==m[2]+16
        f=step(s,f,110);assert f.state.vector[17:22]==m[17:22]
        sequence=[]
        for pick in (first,second):
            f=step(s,f,110);r=option_row(f.state.vector,110+pick);sequence.append((r[1],r[2]));f=step(s,f,110+pick)
        assert deck(f.state.vector)==deck(m)+tuple(sequence)
        f=step(s,f,171);assert f.state.vector[6]==5 and f.state.vector[:3]==(18,71,132) and f.state.vector[12:15]==(1,1,1)
        cases.append(dict(choices=(first,second),cards=sequence,final_gold=f.state.vector[2]))
    for name in ('champ-smith-123','champ-smith-113'):
        q=read(SEARCH/'health'/(name+'.json'));assert q['end']['page']=='REWARD_UNVERIFIED'
        e,s,f=at(candidate,q['seed'],q['actions']);assert f.page=='COMBAT_REWARD'
        g=step(s,f,171);assert g.state.vector[6]==5 and g.state.vector[:3]==(23,71,66)
        cases.append(dict(route=name,last_enemy_to_die=1,exploded_slot=2,skip=True))
    write(HERE/'RESULT.json',dict(seed=src['seed'],prefix=len(src['actions']),original=RETAIL,explosion=59,choices=cases))

if __name__=='__main__':run()
