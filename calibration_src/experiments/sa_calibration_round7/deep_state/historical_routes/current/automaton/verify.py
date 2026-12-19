from copy import deepcopy
from collections import Counter
from hashlib import sha256
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ....gremlin_leader.original import execute
from ....endgame_search.tournament import at,step,read,write
from ..fish import verify as purse
from . import candidate,session
HERE=Path(__file__).resolve().parent
def original():
    cls='monsters.city.BronzeAutomaton';lines=dump((cls,))[cls]['die()V']
    for name in ('onBossVictoryLogic','isDead','isDying','HideHealthBarAction','SuicideAction','GameActionManager.addToTop'):
        assert any(name in s for s in lines)
    text=execute(HERE/'RetailOrb.java','RetailOrb',(cls,'monsters.city.BronzeOrb','actions.common.SuicideAction','relics.OrnamentalFan'))
    output=[s for s in text.splitlines() if s.startswith(('ORB\t','FAN\t'))]
    assert output==['ORB\t42\t0\t0','ORB\t44\t0\t0','FAN\t-1']
    return dict(jar=RETAIL,original_die=lines,original_actions=output)
def run():
    q=read(HERE.parent/'1718091506-physical-fresh.json');seed=q['seed']
    e,s,f=at(candidate,seed,q['actions'][:-1]);before=f
    f=step(s,f,q['actions'][-1]);w=session.battle.r3.ordinary.observer().inspect(e._source._env)
    assert session.retired(before,w) and f.page=='COMBAT_REWARD' and f.policy_mask==f.supported_actions and f.state.vector[1770]==0
    for field in ('in_battle','queue','alive','leader_hp','position'):
        wrong=deepcopy(w)
        if field=='leader_hp':wrong['rows'][1]['hp']=1
        elif field=='position':wrong['physical_order']=[0,2,1]
        else:wrong[field]=1
        assert not session.retired(before,wrong),field
    rows=[]
    for choice in (None,0,1,2):
        e,s,f=at(candidate,seed,q['actions']);owner=e._inner.delegate._reward
        wallet=f.state.vector[2];cards=session.room.game.deck(f.state.vector);keys=f.state.vector[12:15];line=[]
        def take(op,j=0):
            nonlocal f
            a,i=[(a,idx) for a,(kind,idx) in owner.choices.items() if kind==op][j];line.append(a);f=step(s,f,a);return i
        if choice is not None:
            take('gold');assert f.state.vector[2]==wallet+96
            take('potion');assert f.state.vector[17]==5
            take('open');v=f.state.vector;off=322+6*choice;wanted=(int(v[off+1]),int(v[off+2]));take('card',choice)
            assert session.room.game.deck(f.state.vector)==cards+(wanted,) and f.state.vector[2]==wallet+96
        take('proceed')
        assert f.page=='BOSS_CHEST_ROOM' and f.state.vector[12:15]==keys and f.state.vector[0]==30
        rows.append(dict(choice=choice,inputs=line,deck_size=f.state.vector[22],gold=f.state.vector[2],key_bits=keys,room=f.page))
    write(HERE/'RESULT.json',dict(source=q['historical_sha256'],seed=seed,original=original(),public_steps=len(q['actions']),
        wrong_receipts_rejected=5,post_kernel=w,branches=rows,session_sha256=sha256((HERE/'session.py').read_bytes()).hexdigest()))
if __name__=='__main__':run()
