import gzip
import importlib.util
import json
import os
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from functools import lru_cache
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from experiments.ordinary_reward_hooks193.audit import dump
from experiments.policy_backend_hand_order.candidate import PINNED_BUILD,PINNED_SHA,ROOT
from experiments.policy_setup_confirmation.verify import native_points,native_modal_ids,track
from experiments.sa_calibration_round6.reference import read,sha,write
from silent_env.runtime import StaleFrameError
from ..grids.verify import step
from ..triage import RUNS
from . import candidate

HERE=Path(__file__).resolve().parent


def build(temp):
    assert sha(PINNED_BUILD)==PINNED_SHA
    receipt=read(PINNED_BUILD)
    assert all(sha(ROOT/p)==h for p,h in receipt['sources'].items())
    recipe=receipt['modules']['_fixture_setup']
    target=temp/recipe['file'].replace('_fixture_setup','_r7_setup_edge_witness')
    args=list(recipe['args'])
    args[args.index(str(PINNED_BUILD.parent/'sources/_fixture_setup.cpp'))]=str(HERE/'probe.cpp')
    args[-1]=str(target);subprocess.run(args,check=True)
    return target


@lru_cache(maxsize=1)
def probe(path):
    spec=importlib.util.spec_from_file_location('_r7_setup_edge_witness',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def jobs():
    reg=next(p for p in (HERE.parent/'regression').glob('*/RESULT.json') if read(p)['edition']=='experiments.sa_calibration_round7.opening_inventory')
    for group,files in [('fixed704',[reg.with_name('games.jsonl.gz')]),('discovery10000',sorted((RUNS/'discovery-r6').glob('shard-*.jsonl.gz')))]:
        for file in files:
            for line in gzip.open(file,'rt'):
                r=json.loads(line)
                if r['page']=='SETUP_HAND':yield group,r


def check(job):
    group,row,path=job
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(row['seed'])
    for index,a in enumerate(row['actions']):
        if not f.supported_actions[a]:
            return dict(group=group,seed=row['seed'],changed_before=index,page=f.page)
        f=step(s,f,a)
    if f.page!='SETUP_HAND' or not any(f.supported_actions):
        return dict(group=group,seed=row['seed'],other_stop=f.page,gaps=f.action_gaps)
    obj=probe(path)
    hand,draw=obj.cards(e._source._env,f.engine_steps);n=len(hand)
    ids=list(range(n))
    assert len({c[1] for c in hand})==n and all(f.state.vector[1253+6*j]==c[0] for j,c in enumerate(hand))
    for j in range(n):
        pos=ids.index(j);old=f;f=step(s,f,110+pos)
        ids.pop(pos)
        assert f.state.vector[2684+j]==-1 and f.state.vector[28]==1 and f.supported_actions[172] and f.supported_actions[179]
        try:step(s,old,110+pos)
        except StaleFrameError:pass
        else:raise AssertionError('Reused Setup hand choice')
        assert obj.cards(e._source._env,f.engine_steps)==(hand,draw)
        f=step(s,f,179);ids.append(j)
        assert f.state.vector[2684+j]==n and all(f.supported_actions[110+k] for k in range(n))
    # Replace with a specific positive-cost occurrence where possible and observe its identity/once-only cost.
    chosen=next((j for j in reversed(ids) if hand[j][3]>0),ids[-1])
    first=next(j for j in ids if j!=chosen)
    f=step(s,f,110+ids.index(first));ids.remove(first)
    f=step(s,f,110+ids.index(chosen));ids.remove(chosen);ids.append(first)
    assert f.state.vector[2684+chosen]==-1 and f.supported_actions[172]
    before=f;f=step(s,f,172)
    now,stack=obj.cards(e._source._env,f.engine_steps)
    top=list(hand[chosen]);top[5]=int(bool(top[5] or top[3]>0))
    assert now==[hand[i] for i in ids] and stack==draw+[top] and f.engine_steps==before.engine_steps+1
    assert f.state.vector[3118:3121]==(top[0],top[2],2)
    after=f.page;actions=[i for i,b in enumerate(f.supported_actions) if b]
    if actions:
        f=step(s,f,170 if 170 in actions else actions[0])
    return dict(group=group,seed=row['seed'],floor=int(before.state.vector[3]),n=n,physical_slot=chosen,chosen=e._source._backend.CARD_IDS[top[0]-1],
                duplicate_copies=sum(c[0]==top[0] for c in hand),uid=top[1],draw_top_uid=stack[-1][1],base_cost=top[3],
                free_to_play=bool(top[5]),belt=list(before.state.vector[17:22]),fully_enumerated=before.policy_mask is not None,
                next_page=after,actions_after=actions,page_after_next=f.page)


def main():
    methods=dump(('actions.unique.SetupAction',))['actions.unique.SetupAction']['update()V']
    body='\n'.join(methods)
    assert body.count('AbstractCard.freeToPlayOnce')==2 and body.count('CardGroup.moveToDeck')==2 and 'HandCardSelectScreen.open' in body
    points=native_points();track()
    screens=[dict(capture=p.evidence['capture_id'],hash=p.evidence['bridge_raw_sha256'],actions=sorted(native_modal_ids(p.payload))) for p in points if p.payload['screen']=='HAND_SELECT']
    assert len(screens)==7
    with TemporaryDirectory() as temp:
        path=build(Path(temp))
        with ProcessPoolExecutor(3) as workers:
            cases=list(workers.map(check,[(g,r,str(path)) for g,r in jobs()]))
    ok=[r for r in cases if 'draw_top_uid' in r]
    counts={k:dict(old=sum(r['group']==k for r in cases),resolved=sum(r['group']==k for r in ok),continued=sum(r['group']==k and bool(r['actions_after']) for r in ok))
            for k in ('fixed704','discovery10000')}
    report=dict(repaired=counts,retail_fixture_frames=len(points),original_pick_screens=screens,in_place_selections=sum(r['n'] for r in ok),
                old_action_prefixes=True,source_sha=sha(HERE/'session.py'),cases=cases)
    write(HERE/'RESULT.json',report);print(counts,report['in_place_selections'])


if __name__=='__main__':main()
