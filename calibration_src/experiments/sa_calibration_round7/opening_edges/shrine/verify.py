from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path

from experiments.ordinary_reward_hooks193.audit import dump
from experiments.sa_calibration_round6.reference import read,sha,write
from experiments.wing_removal_640.session import current_deck
from ...grids.verify import step
from ...grids.session import PREFIX
from ...triage import RUNS
from . import candidate
from .original import original_heal
from .session import ACCEPT,INTRO,TIERS

HERE=Path(__file__).resolve().parent


def targets():
    base=next(p for p in (HERE.parents[1]/'regression').glob('*/RESULT.json') if read(p).get('edition')=='experiments.sa_calibration_round7.events_and_grids')
    with gzip.open(base.with_name('games.jsonl.gz'),'rt') as file:
        for line in file:
            r=json.loads(line)
            if r['engine_floor'] and r['page']=='GRID_UNVERIFIED':yield ('fixed704',r)
    representatives={}
    for j in range(32):
        with gzip.open(RUNS/'discovery-r6'/f'shard-{j:04}.jsonl.gz','rt') as file:
            for l in file:
                r=json.loads(l)
                if r['page']!='GRID_UNVERIFIED' or not r['engine_floor']:continue
                prev=r['stop']['before'];post=r['stop']['after']
                if prev.get('event') in ('WHEEL_OF_CHANGE','WING_STATUE') or 'MAP' in prev['scene']:
                    key=prev.get('event') or 'map'
                    sub=representatives.setdefault(key,[]);sub.append(r)
    for sub in representatives.values():
        for row in sorted(sub,key=lambda r:(len(r['actions']),r['seed']))[:10]:
            yield ('discovery_sample',row)


def check(job):
    group,r=job;e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(r['seed'])
    for aid in r['actions']:
        if not f.supported_actions[aid]:return None
        f=step(s,f,aid)
    p=getattr(e,'_r7_picker',None)
    if not p or p.label not in ('WHEEL_OF_CHANGE','WING_STATUE','BONFIRE_SPIRITS') or f.page not in (INTRO,ACCEPT,PREFIX+'GRID'):
        return None
    context=p.label
    intro=[]
    while f.page in (INTRO,ACCEPT):
        assert f.supported_actions[110] and f.state.vector[9]>0
        intro.append(f.page)
        f=step(s,f,110)
    cards=current_deck(e)
    names=e._source._backend.CARD_IDS
    slots={}
    for j in p.selectable:
        i=p.positions[j];name=names[cards[i][0]-1];tier=TIERS.get(name,'other')
        slots[tier]=j
    # Prefer an acquired card, keeping a second same-name basic card as a separate branch.
    checks=[]
    for tier,j in slots.items():
        if checks:
            e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(r['seed'])
            for a in r['actions']:f=step(s,f,a)
            while f.page in (INTRO,ACCEPT):f=step(s,f,110)
            p=e._r7_picker
        before=f;idx=p.positions[j];card=names[cards[idx][0]-1]
        assert f.state.vector[2684+j]==203+idx and f.supported_actions[110+j]
        f=step(s,f,110+j)
        assert f.state.vector[28]==1 and f.state.vector[325+6*j]==1 and current_deck(e)==cards
        f=step(s,f,173)
        assert f.state.vector==before.state.vector
        f=step(s,step(s,f,110+j),172)
        assert f.page==PREFIX+'LEAVE' and f.state.vector[2969]==2 and current_deck(e)==cards[:idx]+cards[idx+1:]
        after=f.state.vector[:3];f=step(s,f,110)
        assert f.state.vector[6]==5 and any(f.supported_actions) and after==f.state.vector[:3]
        checks.append(dict(tier=tier,name=card,slot=j,position=idx,before=before.state.vector[:3],after=after))
    return dict(group=group,seed=r['seed'],source=context,opening=tuple(intro),branches=checks)


def original():
    d=dump(('events.shrines.GremlinWheelGame','events.exordium.GoldenWing','events.shrines.Bonfire','events.shrines.Bonfire$1'))
    for cls,key in (('events.shrines.GremlinWheelGame','applyResult()V'),('events.exordium.GoldenWing','buttonEffect(I)V'),('events.shrines.Bonfire','buttonEffect(I)V')):
        x='\n'.join(d[cls][key])
        assert all(q in x for q in ('CardGroup.getPurgeableCards','CardGroup.getGroupWithoutBottledCards','GridCardSelectScreen.open'))
    b=d['events.shrines.Bonfire']
    button='\n'.join(b['buttonEffect(I)V'])
    assert all(q in button for q in ('Bonfire$CUR_SCREEN.CHOOSE','Bonfire.openMap','Bonfire.cardSelect'))
    reward='\n'.join(b['setReward(Lcom/megacrit/cardcrawl/cards/AbstractCard$CardRarity;)V'])
    assert all(q in reward for q in ('LDC Spirit Poop','Circlet','ICONST_5','BIPUSH 10','increaseMaxHp','AbstractPlayer.heal'))
    op='\n'.join(b['update()V'])
    assert op.index('Bonfire.setReward')<op.index('CardGroup.removeCard')
    selector='\n'.join(d['events.shrines.Bonfire$1']['<clinit>()V'])
    assert all('$CardRarity.'+r in selector for r in ('CURSE','BASIC','COMMON','SPECIAL','UNCOMMON','RARE'))
    wheel=d['events.shrines.GremlinWheelGame']
    assert 'Random.random(II)I' in '\n'.join(wheel['buttonEffect(I)V']) and 'CardGroup.removeCard' in '\n'.join(wheel['purgeLogic()V'])
    return {k:len(v) for k,v in d.items()}


def main():
    refs=original()
    with ProcessPoolExecutor(3) as workers:
        results=[r for r in workers.map(check,targets()) if r]
    headless=original_heal(results)
    out=dict(original_bonfire_rewards=headless,inputs=refs,repaired=dict(Counter(r['group'] for r in results)),groups=dict(Counter(r['source'] for r in results)),
             weighted_branches=dict(Counter(q['tier'] for r in results for q in r['branches'])),source_sha=sha(HERE/'session.py'),cases=results)
    write(HERE/'RESULT.json',out)
    print(out['repaired'],out['groups'],out['weighted_branches'])


if __name__=='__main__':main()
