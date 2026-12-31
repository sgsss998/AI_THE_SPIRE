"""Start at Neow, build for four energy and use bounded searches on independent boss combat copies."""
from importlib import import_module
from time import monotonic
from .compact import build
from .keys import prefer
from .tournament import ed as DEFAULT,solver
from ..natural.opening_portfolio import game as opening
from ..natural.run import follow,playable,replay
from ..gremlin_leader.verify import at,step


def public_battle(edition,seed,line,proposal,planner):
    e,s,f=at(edition,seed,line);public=list(line)
    for expected,raw_actions in proposal:
        if planner.key(e._source._env)!=expected:return None
        for raw in raw_actions:
            aid=next((a for a in playable(e,s,raw) if a is not None and f.supported_actions[a]),None)
            if aid is None:return None
            f=step(s,f,aid);public.append(aid)
    return public


def game(seed,edition=DEFAULT,cap=1800,verify=True,collect_keys=False):
    """Three deterministic phases; no existing seeds, saved games or action recordings are read."""
    begin=monotonic();ed=import_module(edition) if isinstance(edition,str) else edition
    priority=prefer if collect_keys else None
    second=prefer(build('swap_poison')) if collect_keys else build('swap_poison')
    first=opening(seed,edition=ed,width=90,verify=False,cap=cap,priority=priority)
    picker=next((m for m in first['milestones'] if m.get('page')=='BOSS_RELIC_PICKER' and m.get('act')==1 and m.get('floor')==17),None)
    record=first;checked=0;public_wins=0;variant_used=None
    if picker and picker['step']<cap:
        prefix=first['actions'][:picker['step']]
        _,_,f=at(ed,seed,prefix)
        legal=[a for a,b in enumerate(f.supported_actions) if b]
        pick=second(f,legal)
        if pick is None:pick=next(a for a in legal if 110<=a<113)
        record=follow(seed,-240,0,edition=ed,explicit_actions=prefix+[pick],opening_record={},cap=cap,flavor=62,
                      defensive=True,commit_choices=True,boss_style=6,planned_rooms=second)
        boss_entry=next((m for m in record['milestones'] if m.get('floor')==32 and m.get('screen')==5),None)
        if boss_entry:
            prefix=record['actions'][:boss_entry['step']+1]
            e,_,f=at(ed,seed,prefix)
            if f.state.vector[4:9]==(2,20,9,1,7) and not f.done:
                planner=solver()
                for variant in range(12):
                    checked+=1
                    proposal=planner.plan(e._source._env,220,variant)
                    if not proposal['win']:continue
                    candidate=public_battle(ed,seed,prefix,proposal['moves'],planner)
                    if candidate is None or len(candidate)>cap:continue
                    public_wins+=1;variant_used=variant
                    record=follow(seed,-90,0,edition=ed,explicit_actions=candidate,opening_record={},cap=cap,
                                  flavor=62,defensive=True,commit_choices=True,boss_style=6,planned_rooms=prefer(None) if collect_keys else None)
                    break
    record['policy']='act3_keys' if collect_keys else 'boss_relic_and_poison';record['source']='Normal Silent A20; no replay file or seed-specific advice.'
    record['boss_plan_variants']=checked;record['physically_playable_wins']=public_wins;record['chosen_boss_plan']=variant_used
    if verify:record['independent_replay']=replay(record)
    record['policy_wall_seconds']=round(monotonic()-begin,2)
    return record

if __name__=='__main__':
    from argparse import ArgumentParser
    from pathlib import Path
    from ..natural.run import write
    p=ArgumentParser();p.add_argument('seed',type=int);p.add_argument('--out',required=True,type=Path)
    a=p.parse_args();q=game(a.seed);write(a.out,q);print(q['peak'],q['reason'],q['policy_wall_seconds'],q['trace'])
