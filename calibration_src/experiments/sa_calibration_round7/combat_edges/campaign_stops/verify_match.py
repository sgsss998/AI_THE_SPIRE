from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import RETAIL,JAR,dump
from experiments.sa_calibration_round7.triage import rows
from ...match_board import verify as board
from ...death_family.verify import step,deep
from . import candidate, survey

ORIGINAL={
 "ASTROLABE":"Astrolabe","NEOWS_LAMENT":"NeowsLament","GOLDEN_IDOL":"GoldenIdol","VELVET_CHOKER":"VelvetChoker",
 "RUNIC_DOME":"RunicDome","CURSED_KEY":"CursedKey","PHILOSOPHERS_STONE":"PhilosopherStone","SNECKO_EYE":"SneckoEye",
 "CENTENNIAL_PUZZLE":"CentennialPuzzle","ANCHOR":"Anchor","WHETSTONE":"Whetstone","SOZU":"Sozu","BUSTED_CROWN":"BustedCrown",
}

def retail():
    assert survey.disk.sha(JAR)==RETAIL
    rules=dump(tuple("relics."+name for name in ORIGINAL.values()))
    result={}
    for name,cl in ORIGINAL.items():
        methods=rules["relics."+cl];names={k.split("(")[0] for k in methods}
        assert not names&{"onObtainCard","onPreviewObtainCard","onMasterDeckChange"},(name,names)
        result[name]=dict(cls=cl,methods=sorted(names),sha256=sha256(repr(methods).encode()).hexdigest())
    return dict(jar=RETAIL,classes=result,original_match_file=survey.disk.sha(board.EXPERIMENTS/'match_retail193/SAME_SEED.json'))

def fetch():
    cases={r["seed"]:dict(seed=r["seed"],actions=r["actions"],groups=r["groups"]) for r in survey.gather() if any("matchSeen" in x for x in r['cause'])}
    for _,r in rows(survey.ROOT/'runs/discovery-r6'):
        if any("matchSeen" in x for x in r['cause']):
            if r['seed'] not in cases:cases[r['seed']]=dict(seed=r['seed'],actions=r['actions'],groups=[])
            cases[r['seed']]['groups'].append('discovery10000')
    return list(cases.values())

def replay(runtime,r):
    e=runtime.make_engine();s=runtime.make_session(e);f=s.reset(r['seed'])
    for j,a in enumerate(r["actions"]):
        if not f.supported_actions[a]:return e,s,f,j
        f=step(s,f,a)
    return e,s,f,len(r["actions"])

def verify(r):
    e,s,f,n=replay(candidate,r);row=dict(seed=r['seed'],groups=r['groups'],prefix=len(r['actions']),same_inputs=n)
    if n!=len(r["actions"]):return dict(row,result="changed_earlier",current=f.page)
    _,_,old,_=replay(survey.release,r)
    if old.page==board.original.INTRO:return dict(row,result="already_covered")
    if f.page!=board.original.INTRO:return dict(row,result="still_stopped",page=f.page,gaps=f.action_gaps)
    assert not deep.allowed(old)
    initial=board.faces(e,f);records=[];inventory=f.state.vector[32:112];deck_start=board.original.deck(f.state.vector)
    for page in (board.original.RULES,board.original.PLAY):
        f=step(s,f,110);assert f.page==page
    for j in range(5):
        layout=board.read_board(e._raw,int(f.state.vector[326]))
        cell=layout.selectable[0]
        partners=[i for i in layout.selectable if i!=cell and initial[2*i:2*i+2]==initial[2*cell:2*cell+2]]
        assert partners
        other=partners[0];old_deck=board.original.deck(f.state.vector)
        f=board.flip(s,e,f,cell);assert f.state.vector[323+6*cell]==initial[2*cell]
        f=board.flip(s,e,f,other)
        assert board.original.deck(f.state.vector)==old_deck+(initial[2*cell:2*cell+2],)
        records.append([cell,other,int(initial[2*cell])])
    assert f.page==board.original.COMPLETE and f.state.vector[32:112]==inventory
    f=step(s,f,110);assert f.state.vector[6]==5 and deep.allowed(f) and len(board.original.deck(f.state.vector))==len(deck_start)+5
    return dict(row,result="restored",old=old.action_gaps,matched=records,after=f.page,held=[survey.RELIC[int(x)] for x in inventory[::2] if x])

if __name__=='__main__':
    cases=fetch()
    with ProcessPoolExecutor(2) as pool:data=list(pool.map(verify,cases))
    res=dict(original=retail(),rows=data);survey.disk.write(survey.HERE/'MATCH.json',res)
    print(survey.Counter(x['result'] for x in data))
