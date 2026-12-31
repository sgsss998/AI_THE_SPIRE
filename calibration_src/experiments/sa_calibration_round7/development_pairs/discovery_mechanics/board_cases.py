"""Exhaust physical first-pair choices for each retained game and provide exact original-trial inputs."""
from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
from . import survey, match_edition
from ...match_inventory.session import board
from ...deep_events.v70_encounters.verify import fork_each
from ...match_board.observation import faces
from ...late_shops.courier.supplies.session import reader
from ...event_results.session import deck
from ... import campaign

def one(i):
    case=campaign.read(survey.HERE/f'{i}.json'); job=case['job']; rng=job['process_rng']
    e=match_edition.make_engine(process_words=rng['initial_words'],purchase_sound=rng['shop_pitch'])
    s=match_edition.make_session(e);f=s.reset(job['seed'])
    prefix=list(case['actions'])
    pending=[]
    while prefix and 105<=prefix[-1]<110:pending.insert(0,prefix.pop())
    for a in prefix[:-1]:f=survey.step(s,f,a)
    assert f.state.vector[6]==5,(i,len(case['actions']),f.page,f.state.vector[6])
    stream=reader().snapshot(e._source._env)['card']
    f=survey.step(s,f,prefix[-1]); names=e._source._backend.CARD_IDS
    assert f.page==board.INTRO and survey.legal(f)==sorted([110,*pending]),(i,f.page,survey.legal(f))
    base=f.state.vector
    cfg=dict(index=i,seed=job['seed'],floor=int(base[3]),hp=list(base[:3]),relics=case['relics'],
             belt=[survey.POT.get(z) for z in base[17:17+int(base[16])]],
             deck=[[names[c-1],u] for c,u in deck(base)],card_rng=[stream[1],stream[2],stream[0]])
    for a in pending:
        prior=faces(e,f)
        f=survey.step(s,f,a)
        assert faces(e,f)==prior and f.page==board.INTRO and not f.state.vector[17+a-105]
    f=survey.step(s,survey.step(s,f,110),110)
    layout=faces(e,f); original=deck(base)
    cfg['layout']=[names[layout[n]-1] for n in range(0,24,2)]
    campaign.write(survey.HERE/f'MATCH_START_{i}.json',cfg)
    def choice(index):
        return next(a for a,b in board.read_board(e._raw,5).bindings().items() if b==81+index)
    def branch(pair):
        a,b=pair
        x=survey.step(s,f,choice(a))
        assert board.read_board(e._raw,5).first==a and x.policy_mask==x.supported_actions
        y=survey.step(s,x,choice(b))
        picked=layout[2*a:2*a+2]
        hit=picked==layout[2*b:2*b+2]
        assert deck(y.state.vector)==original+((picked,) if hit else ()) and y.state.vector[:3]==base[:3]
        assert y.state.vector[32:112]==base[32:112] and y.policy_mask==y.supported_actions
        return [a,b,bool(hit)]
    paths=fork_each(list(permutations(range(12),2)),branch)
    while f.page==board.PLAY:f=survey.step(s,f,next(a for a in survey.legal(f) if 110<=a<122))
    assert f.page==board.COMPLETE and survey.step(s,f,110).state.vector[6]==5
    receipt=dict(index=i,job=job,signature=match_edition.interface_signature().state_sha256,pairs=paths,exit_to_map=True)
    campaign.write(survey.HERE/f'MATCH_PAIRS_{i}.json',receipt)
    print(i,len(paths),sum(x[2] for x in paths),flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(one,[654,1073,1143,1363,1562,1585,1620]))
