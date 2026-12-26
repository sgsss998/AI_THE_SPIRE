"""Verify native UUIDs, real RNG calls and every simulated outcome, then perturb key witnesses."""
from copy import deepcopy
from pathlib import Path
from . import source,candidate,session
from ... import campaign
HERE=source.HERE

def validate(native,matched):
    rows=native['rows'];cfg=native['inputs'];start,finish=rows[0]['deck'],rows[-1]['deck']
    ids=[r[0] for r in start];picked=[ids[i] for i in cfg['pos']];selected=[]
    if len(picked)!=len(set(picked)) or picked!=native['picked'] or matched['native_selected']!=picked:return False
    if [x for x in start if x[0] not in picked]!=[x for x in finish if x[0] in ids]:return False
    added=[c for c in finish if c[0] not in ids]
    if added!=native['added'] or added!=matched['added'] or len(added)!=len(set(c[0] for c in added)):return False
    cur=tuple(map(int,cfg['rng']));outputs=[]
    for j,index in enumerate(cfg['pos']):
        before,after=native['trace'][2*j:2*j+2];card=start[index];origin=card[1]
        if not (before['uses_misc_rng'] and after['uses_misc_rng'] and before['phase']=='before' and after['phase']=='after'
                and before['uuid']==after['uuid']==card[0] and before['face']==after['face']==origin
                and tuple(map(int,before['rng']))==cur and not before['upgrade_argument']):return False
        k={'CURSE':'curse','COLORLESS':'colorless','GREEN':'green'}.get(before['color'])
        if k is None:return False
        pool=[name for name in session.event.POOLS[k] if name!=origin];rng=session.event.effects.Sequence(cur)
        outputs.append(pool[rng.integer(len(pool))]);cur=rng.state()
        if cur!=tuple(map(int,after['rng'])):return False
    if outputs!=[c[1] for c in added] or cur!=tuple(matched['frames'][-1]['rng']):return False
    for z in rows:
        s=z['selected']
        if z['screen']=='GRID' and (any(pos+1 in cfg['refs'] for pos in z['shown']) or not set(s)<=set(z['shown'])):return False
    return True

def run():
    sig=candidate.interface_signature().state_sha256;manifest={};tested=[]
    for p in sorted(HERE.glob('ORIGINAL_*.json')):
        model=HERE/'paired'/sig/p.name
        native=campaign.read(p);m=campaign.read(model)
        assert m['signature']==sig and m['original']==campaign.sha(p) and native['status']=='settled' and validate(native,m),p.name
        assert len(m['frames'])==len(native['rows']) and len({r[0] for r in native['rows'][0]['deck']})==len(native['rows'][0]['deck'])
        tested.append(dict(index=native['index'],mode=native['mode'],ops=len(m['frames']),positions=native['inputs']['pos'],added=[c[1:] for c in native['added']]))
        manifest[p.name]=campaign.sha(p);manifest[str(model.relative_to(HERE))]=campaign.sha(model)
    sample=campaign.read(HERE/'ORIGINAL_4303_duplicate.json');match=campaign.read(HERE/'paired'/sig/'ORIGINAL_4303_duplicate.json');controls={}
    for key in ('other_duplicate_UUID','swapped_click_order','advanced_RNG','used_card_RNG','wrong_generated_card'):
        n=deepcopy(sample)
        if key=='other_duplicate_UUID':n['trace'][0]['uuid']=n['trace'][2]['uuid']
        if key=='swapped_click_order':n['inputs']['pos'].reverse()
        if key=='advanced_RNG':n['trace'][1]['rng'][2]+=1
        if key=='used_card_RNG':n['trace'][0]['uses_misc_rng']=False
        if key=='wrong_generated_card':n['added'][0][1]='Strike_G'
        controls[key]=not validate(n,match)
    b=campaign.read(HERE/'ORIGINAL_7408_at-1.json');assert len(b['trace'])==2
    binding=b['trace'][0]['bottles'][0];original_index=b['inputs']['refs'][0]-1;uid=b['rows'][0]['deck'][original_index][0]
    assert all(t['bottles']==[binding] for t in b['trace']) and binding['uuid']==uid
    r=deepcopy(b);r['rows'][1]['shown'].append(original_index)
    controls['included_bottled_card']=not validate(r,campaign.read(HERE/'paired'/sig/'ORIGINAL_7408_at-1.json'))
    assert all(controls.values())
    egg=campaign.read(HERE/'ORIGINAL_6997_at-16.json')
    assert egg['inputs']['deck'][16][0]=='Footwork' and egg['added'][0][1:]==['Slice',1]
    matrix=campaign.read(HERE/'MATRIX.json');natural=campaign.read(HERE/'NATURAL.json')
    assert sig==matrix['signature']==natural['signature'] and matrix['full_physical_selections']==2146
    assert all(r['first_semantic'] is None and (r['first_partial'] is None or r['first_partial']['step']>r['old_step']) for r in natural['cases'])
    assert sum(r['reason']=='loss' for r in natural['cases'])==5
    for path in ('MATRIX.json','NATURAL.json','candidate.py','session.py','rules.py','transform.cpp','paired.py','source.py','peer.py',
                 'TransformWatch.java','matrix.py','audit.py','campaign.py','geometry.py','natural.py'):
        manifest[path]=campaign.sha(HERE/path)
    for p in sorted((HERE/'routes'/sig).glob('*.gz')):manifest[str(p.relative_to(HERE))]=campaign.sha(p)
    campaign.write(HERE/'FILES.json',dict(signature=sig,files=manifest))
    campaign.write(HERE/'AUDIT.json',dict(signature=sig,manifest=campaign.sha(HERE/'FILES.json'),native=tested,ordered_java_cases=matrix['full_physical_selections'],
        distinct_java_draws=matrix['original_independent_draws'],controls=controls,bottle=binding,upgraded=egg['added'][0][1:],outcomes=natural['cases']))
    print(sig,len(tested),sum(row['ops'] for row in tested),len(controls))
if __name__=='__main__':run()
