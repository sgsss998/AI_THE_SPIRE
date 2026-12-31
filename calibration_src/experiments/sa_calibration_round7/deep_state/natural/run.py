"""Search only scratch combat copies. Every advanced state in a saved route requires a public action."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import monotonic
from . import noncombat,supply_policy
from .loop_guard import selection_action
from ... import first_act_bosses as runtime
from ...episode import scene,snapshot,option_row,survival_score,fingerprint,select
from ...grids.verify import step
from ...death_family.thief_rewards.observation.build import build
from experiments.sa_calibration_round6.reference import read,write
from silent_env.observation import schema

HERE=Path(__file__).resolve().parent
R7=HERE.parents[1]
@lru_cache(maxsize=1)
def search():
    with TemporaryDirectory() as tmp:return build(tmp,HERE/'search.cpp','_r7_natural_search')
def known(seed):
    for name in ('ROUTE','SLIME_ROUTE'):
        record=read(R7/('combat_edges/guardian/'+name+'.json'))
        if record['seed']==seed:return record
def basis(seed,from_floor=16):
    r=known(seed)
    if r and from_floor>0:
        floor_ix=next((i for i,v in enumerate(r['receipts']) if v['floor']>=from_floor),None)
        return r['actions'][:floor_ix] if floor_ix is not None else []
    return []
def playable(e,s,raw):
    translate=getattr(s,'from_storage',lambda number:number)
    return [translate(b.policy_id) for b in e._source._current.bindings if b.simulator_id==raw]
def follow(seed,budget,start,cap=2500,flavor=0,report=False,edition=runtime,from_record=None,explicit_actions=None,opening_record=None,commit_choices=False,defensive=False,boss_style=0,planned_rooms=None):
    began=monotonic();e=edition.make_engine();s=edition.make_session(e);f=s.reset(seed,ascension=20,final_act=True)
    script=noncombat.archived_rows(opening_record if opening_record is not None else known(seed));out_visits=Counter()
    h=sha256();actions=[];decisions=[];shops=set();stalls=Counter();variants=Counter();moves=[];visits=Counter()
    rng=Random(seed+flavor*397);prefix=explicit_actions if explicit_actions is not None else (basis(seed,start) if from_record is None else read(from_record)['actions']);searches=0;rolls=0;cached=[];pending=[];at=None;last_act=1
    def advance(f,action):
        assert f.supported_actions[action];after=step(s,f,action);h.update(fingerprint(f));actions.append(action);return after
    for action in prefix:f=advance(f,action)
    high=int(f.state.vector[3]);reason='cap'
    while len(actions)<cap:
        if f.done:reason='loss' if e._source._env.lost else 'win';break
        v=f.state.vector;act=int(v[4]);floor=int(v[3]);high=max(high,floor)
        if act!=last_act:
            decisions.append(dict(step=len(actions),act=act,floor=floor,hp=int(v[0]),page=f.page));last_act=act
        legal=[i for i,b in enumerate(f.supported_actions) if b]
        if not legal:reason='public_no_actions';break
        key=None;action=None;core=e._source._env
        if v[7] and v[6]==9:
            planned=search();key=planned.key(core)
            # The kernel planner internally selects a multi-card set atomically.
            # Public remapping requires one still-unselected card per input.
            if commit_choices:
                action=selection_action(f,legal)
                if action is not None:cached=[]
            if (at is not None and key==at and 172 in legal):
                action=172
            if action is None:
                if not cached or cached[0][0]!=key:
                    level=budget if budget<0 or v[8] not in (4,7) else min(100000,budget*4)
                    hp,win,cached=planned.plan(core,level,defensive,boss_style);searches+=1;rolls+=max(0,level)
                    if report:print('search',seed,floor,len(actions),level,hp,win,len(cached),flush=True)
                if cached and cached[0][0]==key:
                    _,options=cached[0];pool=[a for a in playable(e,s,options[0]) if a in legal]
                    if pool:action=pool[0];at=key;cached=cached[1:]
            if action is None:
                variants['adapter_fallback']+=1
                action=172 if 172 in legal else next((a for a in legal if 110<=a<172),170 if 170 in legal else legal[0])
                cached=[]
        else:
            cached=[];at=None
            sig=(floor,f.page,tuple(legal),sha256(bytes(str(tuple(v[:32])),'utf8')).digest())
            n=stalls[sig];stalls[sig]+=1
            if planned_rooms is not None:action=planned_rooms(f,legal)
            if commit_choices and action is None:action=selection_action(f,legal)
            if n>5 and action is None:
                action=next((z for z in (171,173,174,175,176,177) if z in legal),None)
            if action is None and flavor>=50:
                action=supply_policy.choose(f,legal,flavor,shops)
            if action is None and flavor>=30:
                action=noncombat.later_action(f,legal,flavor)
            if action is None and flavor>=10:
                action=noncombat.choose(f,legal,script,out_visits,flavor)
            if action is None:
                action=select(f,legal,rng,'survival',visits)
            decisions.append(dict(step=len(actions),floor=floor,act=act,hp=int(v[0]),page=f.page,action=action,legal=legal,screen=int(v[6])))

        prev=f
        try:f=advance(f,action)
        except (AssertionError,ValueError,RuntimeError,IndexError,KeyError) as ex:
            reason='step_error/'+str(ex);f=prev;break
    return dict(seed=seed,budget=budget,old_prefix=len(prefix),branch_from_floor=start,variant=flavor,edition=edition.__name__,
                signature=(edition.interface_signature().metadata()['state_sha256'] if hasattr(edition,'interface_signature') else None),
                edition_files={p.name:sha256(p.read_bytes()).hexdigest() for p in (Path(edition.__file__).resolve(),*([Path(edition.__file__).with_name('session.py')] if not hasattr(edition,'interface_signature') else []))},
                prior_actions=Path(from_record).name if from_record is not None else None,actions=actions,trace=h.hexdigest(),peak=high,
                reason=reason,end=snapshot(f),milestones=decisions,search_calls=searches,rollouts=rolls,beam_width=max(0,-budget),defensive_search=defensive,boss_style=boss_style,fallbacks=dict(variants),
                seconds=round(monotonic()-began,2))
def replay(record):
    edition=import_module(record['edition']);e=edition.make_engine();s=edition.make_session(e);f=s.reset(record['seed'],ascension=20,final_act=True);h=sha256()
    for a in record['actions']:
        assert f.supported_actions[a];h.update(fingerprint(f));f=step(s,f,a)
    assert snapshot(f)==record['end'] and h.hexdigest()==record['trace']
    return True
def main():
    p=ArgumentParser();p.add_argument('seed',type=int);p.add_argument('--budget',type=int,default=250)
    p.add_argument('--start',type=int,default=16);p.add_argument('--flavor',type=int,default=0);p.add_argument('--verbose',action='store_true');p.add_argument('--edition',default=runtime.__name__)
    a=p.parse_args();record=follow(a.seed,a.budget,a.start,flavor=a.flavor,report=a.verbose,edition=import_module(a.edition))
    record['independent_replay']=replay(record)
    write(HERE/(f'run-{a.seed}-{a.start}-{a.budget}-{a.flavor}.json'),record)
    print(record['seed'],len(record['actions']),record['peak'],record['end']['scene'],record['reason'],record['seconds'],record['search_calls'],flush=True)
if __name__=='__main__':main()
