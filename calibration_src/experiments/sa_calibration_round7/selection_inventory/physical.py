"""Exercise every displayed pick and every selected undo in actual multi-card discard and Gamble decisions."""
from collections import Counter
import json
from pathlib import Path
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.hand_binding_v3.hand_binding import Layout
from ..campaign import write
from ..triage import rows
from ..wall.verify import legal,step
from . import verify_belt as check
from . import audit_costs as audit,belt
HERE=Path(__file__).resolve().parent

def shape(e,f):
    raw=e._raw;order=raw.hand_order;meta=raw.choice_metadata['selection']
    n=len(raw.choice_metadata['choices']);layout=Layout.from_ranks(tuple(int(i) for i in f.state.vector[2684:2684+n]))
    assert order.active and order.remaining==layout.remaining and order.selected==layout.selected
    assert tuple(meta['selected_original_slots_in_order'])==layout.selected
    return layout,meta


def model_button_inventory(f,e):
    a,m=shape(e,f);n=m['pick_count'];selected=len(a.selected)
    picks=set(range(110,110+len(a.remaining))) if selected<n or n==selected==1 else set()
    undos=set(range(179,179+selected))
    confirm=m['task_name']=='GAMBLE' and n==99 or selected==n or (m['can_pick_any_number'] and selected>0) or (m['can_pick_zero'] and (not selected or m['task_name']=='RETAIN'))
    return picks|undos|({172} if confirm else set())


def one(seed,acts,indices):
    logs=[]
    for i in indices:
        e,s,f=check.load(seed,acts[:i]);base,meta=shape(e,f)
        ids=model_button_inventory(f,e)
        assert [k for k in legal(f) if not 70<=k<110]==sorted(ids),(seed,i,legal(f),ids,meta)
        for aid in sorted(ids):
            ee,ss,ff=check.load(seed,acts[:i]);old=ff.state.vector
            out=step(ss,ff,aid);new=out.state.vector
            if aid!=172:
                actual,_=shape(ee,out);expected=base.advance(aid)
                assert actual==expected and old[0:3]==new[0:3]
                assert [new[1253+x*6] for x in actual.remaining+actual.selected]==[old[1253+x*6] for x in expected.remaining+expected.selected]
                where=base.remaining[aid-110] if aid<120 else base.selected[aid-179]
            else:
                assert not ee._raw.hand_order.active or int(old[902])!=int(new[902])
                where=None
            logs.append(dict(index=i,task=meta['task_name'],input=aid,old_remaining=base.remaining,old_selected=base.selected,
                             physical_target=where,confirm=aid==172,next_page=out.page))
    return logs


def original():
    classes=('screens.select.HandCardSelectScreen','actions.common.DiscardAction','actions.unique.RetainCardsAction','potions.ExplosivePotion','potions.DistilledChaosPotion','potions.AbstractPotion','potions.FairyPotion')
    m=dump(classes+('actions.unique.GamblingChipAction',));screen=m[classes[0]];pick=screen['selectHoveredCard()V']
    assert any('IF_ICMPLE ->84' in l for l in pick) and any('IF_ICMPNE ->255' in l for l in pick)
    assert any('selectedCards:' in l for l in screen['updateSelectedCards()V'])
    assert any('.HandCardSelectScreen.open' in l for l in m[classes[1]]['update()V']) and any('.HandCardSelectScreen.open' in l for l in m[classes[2]]['update()V'])
    use='use(Lcom/megacrit/cardcrawl/core/AbstractCreature;)V';explode=m[classes[3]][use];chaos=m[classes[4]][use]
    assert any('DamageAllEnemiesAction' in l for l in explode) and any('addToBot' in l for l in explode)
    assert any('PlayTopCardAction' in l for l in chaos) and any('getRandomMonster' in l for l in chaos) and any('cardRandomRng' in l for l in chaos)
    assert 'ICONST_0' in m[classes[-1]]['canUse()Z'][0]
    assert any('WeMeetAgain' in l for l in m[classes[-2]]['canDiscard()Z'])
    # Distinguish one-slot replacement from mandatory 3-card and unlimited selections.
    g=m['actions.unique.GamblingChipAction']['update()V']
    opened=[i for i,line in enumerate(g) if 'HandCardSelectScreen.open(Ljava/lang/String;IZZ)V' in line]
    assert len(opened)==2 and all('BIPUSH 99' in g[i-3] and all('ICONST_1' in v for v in g[i-2:i]) for i in opened)
    return dict(vanilla_jar=RETAIL,gamble_zero_or_any=True,methods={k:{method:sha256('\n'.join(lines).encode()).hexdigest() for method,lines in vv.items()
        if method in ('selectHoveredCard()V','updateSelectedCards()V','update()V',use,'canDiscard()Z','canUse()Z')} for k,vv in m.items()})


def chaos():
    seed=5148787310191655521;r=next(r for _,r in rows(check.survey.RUNS/'discovery-300-v34') if r['seed']==seed)
    e,ss,f=check.load(seed,r['actions'][:178]);records=[]
    for n,aid in enumerate((70,179,110,172)):
        before=f;f=step(ss,f,aid);v=f.state.vector
        assert not audit.audit_frame(f) and not audit.audit_transition(before,aid,f)
        effects=[(j,k) for j,k in enumerate(v[3173:3223]) if k]
        auto=[(j,v[3223+10*j:3233+10*j]) for j in range(10) if v[3223+10*j]]
        if n<3:assert len(effects)==3 and all(k//6==audit.parent.CHAOS for _,k in effects) and not auto
        else:assert f.page=='DELEGATED' and e._raw.choice_metadata['selection']['task_name']=='DISCARD' and len(auto)==1 and not effects
        records.append(dict(action=aid,page=f.page,queue_effects=effects,queued_cards=auto))
    for _ in range(25):
        if not e._raw.hand_order.active:break
        before=f;a=172 if 172 in legal(f) else 110;f=step(ss,f,a)
        assert not audit.audit_frame(f) and not audit.audit_transition(before,a,f)
        records.append(dict(action=a,next_page=f.page,queued_card_count=sum(bool(f.state.vector[3223+10*j]) for j in range(10))))
    assert not any(f.state.vector[3173:]) and f.page=='DELEGATED' and not e._raw.hand_order.active
    return dict(seed=seed,original_prefix=178,steps=records,source='seeded simulator with original PlayTopCard and potion methods independently inspected')


def main():
    table=json.loads((HERE/'ALL_HANDS.json').read_text());g={}
    ordered=sorted(table['with_hand'],key=lambda r:-max((v['selected'] for v in r['observations'] if v['task']=='GAMBLE'),default=0))
    for r in ordered:
        for f in r['observations']:
            k=f['task']
            if k=='GAMBLE' or k=='DISCARD' and f['required']==3:
                if k not in g:g[k]=[r['seed'],{}]
                if r['seed']==g[k][0]:
                    # Every physical selected slot, including the second and third, and all current remaining slots.
                    g[k][1].setdefault(f['selected'],f['index'])
    src={r['seed']:r for _,r in rows(check.survey.RUNS/'discovery-300-v34')}
    from concurrent.futures import ProcessPoolExecutor
    tests={k:dict(seed=seed,rows=[]) for k,(seed,index) in g.items()}
    with ProcessPoolExecutor(3) as pool:
        work=[(k,pool.submit(one,seed,src[seed]['actions'],[i])) for k,(seed,index) in g.items() for i in index.values()]
        for k,w in work:tests[k]['rows'].extend(w.result())
    write(HERE/'MULTI.json',tests)
    assert any(r['input']==181 for r in tests['DISCARD']['rows']) and any(r['input']==180 for r in tests['GAMBLE']['rows'])
    write(HERE/'PHYSICAL.json',dict(original_rules=original(),multi=tests,chaos=chaos()));print({k:len(v['rows']) for k,v in tests.items()})
if __name__=='__main__':main()
