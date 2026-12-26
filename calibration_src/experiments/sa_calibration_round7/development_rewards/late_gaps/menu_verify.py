from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json
from experiments.sa_calibration_round6.reference import write,sha
from ...death_family.verify import to,step
from ...wall.verify import legal
from ...event_results.session import relics,deck
from ...reward_family.belt_survey import permissions
from . import partials,build
from .survey import HERE
def run(spec):
    sample,r=spec;records=[];e=build.make_engine();s=build.make_session(e);f=s.reset(r['seed'])
    targets={p['i']:p for p in sample['rows']}
    for i,a in enumerate(r['actions']):
        p=targets.get(i)
        if p:
            v=f.state.vector;old=p['legal'];opts=legal(f)
            source=[(d['kind_name'],d['parameters'],d['legal']) for d in e._source._current.choice_metadata['choices']]
            same=all(tuple((a,tuple(b),c))==tuple((d,tuple(e1),f1)) for (a,b,c),(d,e1,f1) in zip(source,p['source'])) and len(source)==len(p['source']) and p['floor']==v[3]
            if not same:
                records.append(dict(i=i,changed_prefix=True));break
            expected=permissions(f) if f.page in ('COMBAT_REWARD','CARD_REWARD') else None
            checked=not f.action_gaps and f.policy_mask==f.supported_actions
            if checked and expected is not None:assert set(opts)==set(expected),(r['seed'],i,opts,expected)
            added=set(opts)-set(old);branches=[]
            for added_action in sorted(added):
                ee,ss,ff=to(build,r['seed'],r['actions'][:i]);b=ff.state.vector
                w=step(ss,ff,added_action).state.vector
                x=b[322+6*(added_action-110):328+6*(added_action-110)] if added_action>=110 else ()
                if added_action in (70,71):
                    assert w[1]==b[1]+5 and w[0]==b[0]+5 and w[17+added_action-70]==0
                elif 105<=added_action<110:
                    before=list(b[17:22]);before[added_action-105]=0;assert w[17:22]==tuple(before)
                elif x[0]==2:
                    assert x[1] in dict(relics(w)) and x[1] not in dict(relics(b))
                    if int(x[1]) in build.menus.events.events.DIRECT_HP:assert w[1]-b[1]==build.menus.events.events.DIRECT_HP[x[1]]
                else:raise AssertionError((i,added_action,x))
                branches.append(dict(action=added_action,row=x,after_hp=w[:2],after_inventory=w[17:24],after_screen=w[6],after_deck=len(deck(w))))
            records.append(dict(i=i,page=f.page,owner=p['owner'],before=old,now=opts,complete=checked,gaps=f.action_gaps,branches=branches))
        try:f=step(s,f,a)
        except Exception as err:
            return dict(seed=r['seed'],batch=sample['batch'],rows=records,interrupted=dict(i=i,error=str(err)))
    return dict(seed=r['seed'],batch=sample['batch'],rows=records)
def tasks():
    old={(g['batch'],g['seed']):g for g in json.loads((HERE/'MENUS.json').read_text()) if g['rows']}
    return [(old[(f,r['seed'])],r) for f,r in partials.jobs() if (f,r['seed']) in old]
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p:data=list(p.map(run,tasks()))
    write(HERE/'MENU_RESULT.json',dict(code=sha(HERE/'menus.py'),games=data))
    rs=[r for g in data for r in g['rows']]
    print(len(data),len(rs),Counter(r.get('complete') for r in rs),sum(len(r.get('branches',[])) for r in rs))
