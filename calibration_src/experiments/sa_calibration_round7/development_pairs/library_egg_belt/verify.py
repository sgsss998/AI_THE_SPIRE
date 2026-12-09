"""Seal direct experiments, reject corrupted comparisons and test stale and impossible policy inputs."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from . import edition,source,paired,original,session

def corrupted():
    rec=source.campaign.read(source.HERE/'paired/6.json')
    read=next(f for f in rec['branch'] if f['op']=='pick6')
    claimed=next(f for f in rec['branch'] if f['op']=='leave')
    def wrong(gold):
        gold[2]+=9;return gold
    bad=[(read,'cards',lambda c:c[:19],'drop last book'),
        (read,'cards',lambda c:[c[1],c[0],*c[2:]],'swap first two physical rows'),
        (read,'cards',lambda c:c[:6]+[[c[6][0],0]]+c[7:],'remove Molten Egg preview upgrade'),
        (read,'controls',lambda a:a+[130],'offer a 21st book'),
        (read,'controls',lambda a:a[1:],'omit first valid row'),
        (read,'skip',lambda x:True,'offer skip after entering books'),
        (read,'confirm',lambda x:True,'offer a second confirmation'),
        (read,'cancel',lambda x:True,'allow return to sleep after reading'),
        (read,'belt_rights',lambda v:[[True,True],v[1]],'allow Gambler’s Brew outside combat'),
        (claimed,'stats',wrong,'pay Ceramic Fish twice'),
        (claimed,'stats',lambda v:[*v[:2],v[2]-9,v[3]],'omit Ceramic Fish payment'),
        (claimed,'deck',lambda d:d[:-1]+[['Deflect',0]],'acquire a different book'),
        (claimed,'deck',lambda d:d[:-1]+[['Slice',0]],'acquire unupgraded Slice')]
    pass_names=[]
    for r,k,edit,n in bad:
        v=deepcopy(r['expected']);paired.compare(r['game'],v);v[k]=edit(v[k])
        try:paired.compare(r['game'],v)
        except ValueError:pass_names.append(n);continue
        raise AssertionError(n)
    return pass_names

def expired():
    e,s,f=source.before(edition);f=source.step(s,f,110);p=e._raw.packet_sha256;init=source.old.reader().random_state(e._source._env)
    tests=[]
    for impossible in (70,71,109,130,171,172,173,177,True):
        try:s.step(impossible,frame_id=f.frame_id,action_version=f.action_version)
        except (UnverifiedSemanticsError,InterfaceMismatch,ValueError):tests.append(str(impossible))
        else:raise AssertionError(impossible)
        assert e._raw.packet_sha256==p and source.old.reader().random_state(e._source._env)==init
    g=source.step(s,f,110);assert g.page=='PERMANENT_CARD_LEAVE'
    try:s.step(110,frame_id=f.frame_id,action_version=f.action_version)
    except (StaleFrameError,UnverifiedSemanticsError):tests.append('second claim using the consumed source frame')
    else:raise AssertionError('stale frame')
    assert g.state.vector[2]==62
    return tests

def rules():
    select={'events.city.TheLibrary':('buttonEffect(I)V','update()V'),'relics.CeramicFish':('onObtainCard',),
            'relics.MoltenEgg2':('onPreviewObtainCard','onObtainCard'),'screens.select.GridCardSelectScreen':('open(Lcom/megacrit/cardcrawl/cards/CardGroup;ILjava/lang/String;Z)V',)}
    out={}
    for name,keys in select.items():
        dl=dump((name,))[name];out[name]={k:b for k,b in dl.items() if k in keys or k.split('(')[0] in keys}
        assert out[name],name
    source.campaign.write(source.HERE/'RETAIL_RULES.json',dict(original=paired.RETAIL,methods=out))

def main():
    original_sig=edition.interface_signature().metadata();pairs=[]
    for i in [*range(20),-1]:
        p=source.campaign.read(source.HERE/'paired'/f'{i}.json')
        assert p['slot']==i and p['signature']==original_sig['state_sha256'] and p['original']==source.campaign.sha(source.HERE/f'RETAIL_{i}.json')
        pairs.append(p)
    raw=source.campaign.read(source.HERE/'SOURCE.json')
    assert len(raw['offers'])==len({x[0] for x in raw['offers']})==20 and raw['end']==raw['predicted_rng']
    assert [p['picked'][:2] for p in pairs[:-1]]==raw['offers']
    assert all(p['branch'][-1]['game']['stats']==[62,66,62,21] for p in pairs[:-1])
    assert pairs[-1]['branch'][-1]['game']['stats']==[66,66,53,21]
    natural=source.campaign.read(source.HERE/'NATURAL.json');assert natural['repeat']['matched'] and natural['signature']==original_sig['state_sha256']
    old=source.campaign.read(source.HERE/'LEGACY.json');assert len(old['records'])==3
    successor=source.campaign.read(source.HERE/'SUCCESSOR.json')
    rules();negative=corrupted();invalid=expired()
    frames=sum(len(p['branch']) for p in pairs)
    legal=sum(sum(q['aid'] is not None for q in p['branch']) for p in pairs)
    rejected=sum(p['native_rejected'] for p in pairs)
    report=dict(signature=original_sig,original=paired.RETAIL,original_branches=21,original_frames=frames,issued_original_inputs=frames-len(pairs),matched_model_inputs=legal,
        original_rejected=rejected,book_positions=list(range(20)),upgraded_attacks=sum(n for c,n in raw['offers']),pool_rng_before=raw['initial'],pool_rng_after=raw['end'],
        state_columns_zero_based_inclusive=[322,441],words_per_book=6,actions=[110,129],low_actions=[81,100],belt_actions=[105,106],
        clicked_copies_created=20,procedural_differences=[{'kind':'rest_to_map','count':1,'evidence':'Rest/sleep leaves the native last-event screen with a single Leave control. Simulator reaches the map in the rest action. Reward, relics, deck, HP, gold and discard rights agree.'}],
        negative_fields=negative,rejected_model_inputs=invalid,old_empty_belt_cases=len(old['records']),
        natural=dict(seed=natural['seed'],old=natural['old_steps'],new=natural['total'],floor=natural['floor'],reason=natural['reason'],cause=natural['cause'],card=raw['offers'][natural['original_book_action']-110],trace=natural['trace'],partial=natural['partial']),
        next_case=successor['after'],scope='Original event reconstructed on the development seed from its actual inventory and pre-read RNG. Report all 20 books, opening menu, post-choice, final map assets, active belt and rejected controls. Map destinations in the fresh temporary room are excluded. Whole-route result is simulator replay.')
    source.campaign.write(source.HERE/'RESULT.json',report)
    files={str(p.relative_to(source.HERE)):source.campaign.sha(p) for p in sorted(source.HERE.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json'}
    source.campaign.write(source.HERE/'FILES.json',dict(signature=original_sig,files=files))
    print(frames,legal,rejected,len(negative),len(invalid),len(files),original_sig['state_sha256'])
if __name__=='__main__':main()
