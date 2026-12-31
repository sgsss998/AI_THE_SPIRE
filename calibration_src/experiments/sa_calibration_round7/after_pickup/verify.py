"""Exercise the original V30 inputs, then claim and reject each independent reward."""
from concurrent.futures import ProcessPoolExecutor
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..event_results.session import deck,relics
from experiments.sa_calibration_round6.reference import write,sha
from silent_env.runtime import StaleFrameError
from . import candidate,sources,session

def choices(frame):
    options={}
    for action in legal(frame):
        if 110<=action<170:
            row=frame.state.vector[322+6*(action-110):328+6*(action-110)]
            kind={1:'card',2:'relic',3:'potion',4:'returned' if row[2] else 'gold',15:'bundle'}[row[0]]
            if kind=='card':kind=f'card{action-110}'
            options[kind]=(action,row)
        else:options[{171:'leave',177:'back'}.get(action,f'discard{action-105}')]=(action,None)
    return options

def check(frame):
    assert frame.page in ('CARD_REWARD','COMBAT_REWARD') and frame.policy_mask==frame.supported_actions and not frame.action_gaps

def exercise(record):
    def fresh():return to(candidate,record['seed'],record['actions'])
    e,s,f=fresh();check(f)
    initial=choices(f);v=f.state.vector
    assert 'leave' in initial
    paths=[[],*[ [k] for k in initial if k not in ('leave','bundle') ]]
    if 'relic' in initial:
        assert v[14]==1 and initial['relic'][1][1]==session.rid('DREAM_CATCHER')
        paths+=[['relic','gold'],['gold','relic']]
    if 'bundle' in initial:
        check(picker:=step(s,f,initial['bundle'][0]))
        cards=[k for k in choices(picker) if k.startswith('card')]
        assert len(cards)==3
        paths+= [['bundle','back']]
        for card in cards:
            paths.append(['bundle',card])
            extras=[k for k in ('returned','gold','potion') if k in initial]
            if extras:paths.append(extras+['bundle',card])
    if 'returned' in initial:paths+=[['returned','gold'],['gold','returned']]
    result=[]
    for path in paths:
        e,s,f=fresh()
        physical=e._source._env
        combat=f.state.vector[8]==5
        monsters=session.money.combat.r3.ordinary.observer().inspect(physical)['rows'] if combat else []
        initial_cards=session.physical_deck().deck(physical)
        bottled=[(i,c[0]) for i,c in enumerate(initial_cards) if c[3]]
        branch=[]
        for kind in [*path,'leave']:
            old=f;before=f.state.vector;a,row=choices(f)[kind]
            f=step(s,f,a);after=f.state.vector
            try:s.step(a,frame_id=old.frame_id,action_version=old.action_version)
            except StaleFrameError:pass
            else:raise AssertionError('Reward accepted a stale command')
            if kind in ('gold','returned'):assert after[2]==before[2]+row[1]
            else:assert after[2]==before[2]
            if kind=='potion':
                slot=next(i for i in range(int(before[16])) if not before[17+i]);assert after[17+slot]==row[1]
            if kind.startswith('discard'):assert before[17+a-105] and not after[17+a-105]
            if kind.startswith('card'):assert deck(after)==deck(before)+((row[1],row[2]),)
            else:assert deck(before)==deck(after)
            if kind=='relic':assert relics(after)==relics(before)+((row[1],0),) and before[14]==after[14]==1
            else:assert relics(before)==relics(after)
            if kind=='leave':assert after[6]==5
            else:check(f)
            latest=session.physical_deck().deck(physical)
            assert [(i,c[0]) for i,c in enumerate(latest) if c[3]]==bottled
            branch.append(dict(choice=kind,action=a,row=row,page=f.page,delta_gold=after[2]-before[2],hp=after[:2],
                               belt=after[17:22],deck_size=after[22],new_card=deck(after)[-1],bottled=bottled))
        result.append(branch)
    return dict(seed=record['seed'],prefix=len(record['actions']),floor=v[3],old_page=record['page'],initial=initial,
                initial_gold=v[2],initial_belt=v[17:22],bottled=bottled,
                combatants=[{k:m[k] for k in ('id','hp','escaping','targetable')} for m in monsters],branches=result)

def run():
    cases=[r for r in sources.records() if r['page']=='REWARD_UNVERIFIED']
    with ProcessPoolExecutor(3) as pool:out=list(pool.map(exercise,cases))
    write(sources.HERE/'RESULT.json',dict(source=sha(sources.HERE/'session.py'),games=out))
    print(len(out),sum(len(r['branches']) for r in out),sum(len(b) for r in out for b in r['branches']))
if __name__=='__main__':run()
