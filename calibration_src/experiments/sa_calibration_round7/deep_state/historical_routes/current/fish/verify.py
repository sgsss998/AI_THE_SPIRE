from pathlib import Path
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ....gremlin_leader.original import execute
from ....endgame_search.tournament import read,write,step,at
from .....development_rewards.encounters import session as g
from . import candidate,session
HERE=Path(__file__).resolve().parent
def native():
    src=('relics.CeramicFish','relics.Ectoplasm','core.CardCrawlGame')
    run=execute(HERE/'RetailFish.java','RetailFish',src)
    lines=[s.split('\t')[1:] for s in run.splitlines() if s.startswith('PAYMENT\t')]
    assert lines==[['false','270','341','350'],['true','270','270','270']]
    return dict(jar=RETAIL,executed=['AbstractPlayer.gainGold','CeramicFish.onObtainCard'],rows=lines)
def branch(q,moves):
    e,s,f=at(candidate,q['seed'],q['actions']);before=f.state.vector
    assert f.page=='COMBAT_REWARD' and f.policy_mask==f.supported_actions and not f.action_gaps
    allrows=[{'kind':x['kind_name'],'args':x['parameters'][:3]} for x in e._raw.choice_metadata['choices']]
    owner=e._inner.delegate._reward
    deck=g.game.deck(before);gold=before[2];belt=list(before[17:22]);executed=[]
    for move in moves:
        op,j=(move[:4],int(move[-1])) if move.startswith('card') else (move,0)
        choices=owner.choices
        matches=[(a,i) for a,(kind,i) in choices.items() if kind==op]
        a,idx=matches[j]
        if op=='gold':gold+=owner.rows[idx][1]
        if op=='card':card=owner.rows[idx];deck+=((int(card[1]),int(card[2])),);gold+=9
        if op=='potion':belt[belt.index(0)]=owner.rows[idx][1]
        if op=='discard':belt[idx]=0
        assert f.supported_actions[a]
        f=step(s,f,a);v=f.state.vector;executed.append(a)
        assert v[2]==gold and g.game.deck(v)==deck and list(v[17:22])==belt
        if op!='proceed':assert f.policy_mask==f.supported_actions and not f.action_gaps
    assert f.page=='BOSS_CHEST_ROOM'
    return dict(semantic=moves,inputs=executed,initial_rows=allrows,gold=gold,deck=len(deck),belt=belt,landing=f.page)
def run():
    q=read(HERE.parent/'1718091506-baseline.json')
    tests=[('proceed',),('open','back','proceed'),('gold','potion','open','card0','proceed'),
           ('open','card1','potion','discard','gold','proceed'),('potion','gold','open','card2','proceed')]
    result=dict(retail=native(),seed=q['seed'],prefix=len(q['actions']),source=q['original_sha256'],
                branches=[branch(q,actions) for actions in tests],session_sha256=sha256((HERE/'session.py').read_bytes()).hexdigest())
    write(HERE/'RESULT.json',result)
if __name__=='__main__':run()
