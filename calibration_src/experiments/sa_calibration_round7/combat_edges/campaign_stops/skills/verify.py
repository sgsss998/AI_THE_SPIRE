from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from pathlib import Path
from dataclasses import replace
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round7.triage import rows
from ....death_family.verify import step,deep
from ....oracles import physical
from ...last_stops.choices import session as cards
from .. import survey,verify_match
from . import candidate,session
HERE=Path(__file__).resolve().parent
KEYS=('WARCRY','SECRET_TECHNIQUE')

def cases():
    result={}
    def add(r,group):
        if not any(task in r['cause'][0] for task in KEYS):return
        key=(r['seed'],tuple(r['actions']));obj=result.setdefault(key,dict(seed=r['seed'],actions=r['actions'],groups=[]));obj['groups'].extend(group)
    for r in survey.gather():add(r,r['groups'])
    for _,r in rows(survey.ROOT/'runs/discovery-r6'):
        if r['cause']:add(r,['discovery10000'])
    return list(result.values())

def job(r):
    e,s,f,n=verify_match.replay(candidate,r)
    ret=dict(seed=r['seed'],same_prefix=n,prefix=len(r['actions']),groups=r['groups'],page=f.page,gaps=f.action_gaps)
    if n<len(r['actions']) or f.page not in (cards.HAND_PAGE,session.GRID):return ret
    count=sum(f.supported_actions)
    if not count:return ret
    full=r['seed'] in (2000065,3000066,6287572773565699541)
    branches=[]
    for pos in (range(count) if full else [count-1]):
        if len(branches):e,s,f,_=verify_match.replay(candidate,r)
        old=cards.cards(e)
        if f.page==cards.HAND_PAGE:
            click=110+pos;g=step(s,f,click);assert cards.cards(e)==old and g.state.vector[2684+pos]==-1
            f2=step(s,g,172);actual=cards.cards(e)
            assert actual[2]==old[2]+(old[0][pos],)
            assert actual[0]==old[0][:pos]+old[0][pos+1:]
            desired=old[0][pos]
        else:
            slots=tuple(session.probe().grid(e._source._env,f.engine_steps));index=slots[pos];card=old[2][index]
            f2=step(s,f,session.choice_action(pos));actual=cards.cards(e)
            assert old[2][:index]+old[2][index+1:]==actual[2] and actual[0]==old[0]+(card,)
            desired=card
        assert not physical.audit_frame(f2)
        branches.append(dict(row=pos,selected=desired,next=deep.allowed(f2)))
    return dict(ret,choices=count,branches=branches)

def rules():
    checks={'cards.red.Warcry#use':('DrawCardAction','PutOnDeckAction'),
            'cards.colorless.ThinkingAhead#use':('DrawCardAction','PutOnDeckAction'),
            'actions.common.PutOnDeckAction#update':('HandCardSelectScreen.open','selectedCards','moveToDeck'),
            'cards.colorless.SecretTechnique#use':('SkillFromDeckToHandAction',),
            'actions.unique.SkillFromDeckToHandAction#update':('CardType.SKILL','addToRandomSpot','GridCardSelectScreen.open','selectedCards')}
    out={}
    for term,refs in checks.items():
        cl=term.split('#')[0]; data=dump((term,))[cl];code='\n'.join(next(iter(data.values())))
        assert all(k in code for k in refs)
        out[term]=sha256(code.encode()).hexdigest()
    assert survey.disk.sha(JAR)==RETAIL
    return dict(original_jar=RETAIL,methods=out)

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:results=list(pool.map(job,cases()))
    out=dict(cases=results,rules=rules(),counts=dict(Counter(r['page'] for r in results)))
    survey.disk.write(HERE/'RESULT.json',out);print(out['counts'],flush=True)
