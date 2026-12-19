"""Compare six original post-turn choices and three independent original targeted strikes."""
from hashlib import sha256
import gzip,json
from . import edition
from ..registered_dagger_boundary import source as original
from ..registered_three_shapes import source,position
from ..act_two_registered_grids.paired import fork_test
from ..following_combat.capture import replay,step,legal
from ...double_split.coordinates import encode
from ...background_native.offscreen_probe import RETAIL
from ... import campaign

SCRIPTS={'apparition':[0],'wail':[1],'flask':[2],'acro':[3],'defend':[4],'end':[170],
         'discard':[3,110,172],'target1':[3,110,172,25],'target4':[3,110,172,35],'target5':[3,110,172,45]}
SCRIPTS.update({'undo':[3,110,179],**{'replace'+str(i):[3,110,110+i] for i in range(6)}})

def menu(frame,row):
    if row['page']!='NONE':return None
    assert all(p['id']=='Potion Slot' for p in row['potions'])
    expected=[170]
    if frame.state.vector[edition.START]==edition.MARKER:
        storage={p:i for i,p in enumerate(frame.snake_roster.positions())}
    else:
        storage={i:i for i in range(len(row['actors']))}
    for j,card in enumerate(row['hand']):
        if not card[3]:continue
        if not card[4]:expected.append(j);continue
        for pos,m in enumerate(row['actors']):
            if m['current_hp'] and not m['is_gone'] and not m['half_dead']:
                expected.append(encode('play',j,storage[pos]))
    return sorted(expected)
def compare(e,f,row,identities=None):
    check=edition.checks.audit_frame(f)
    assert not check,check
    if row['page']=='GAME_OVER':
        assert f.done and f.state.vector[0]==row['hp']==0 and not legal(f)
        return dict(hp=0,menu=[],terminal=True)
    assert f.snake_roster is not None and len(f.snake_roster.bodies)==len(row['actors'])
    hp=[m['current_hp'] for m in row['actors']]
    s=source.snapshot(e,f);raw=position.read(e)
    assert (list(f.state.vector[:3]),int(f.state.vector[900]),int(f.state.vector[901]),int(f.state.vector[902])+1)==([row['hp'],row['maximum'],row['gold']],row['block'],row['energy'],row['turn'])
    for body,m in zip(f.snake_roster.bodies,row['actors']):
        assert m['max_hp']==body.maximum
        if f.snake_roster.heads[body.slot]!=body.identity:
            assert m['current_hp']==0 and m['is_gone']
            continue
        phys=s['rows']['rows'][body.slot]
        assert (phys['hp'],phys['max'],phys['block'],phys['targetable'])==(m['current_hp'],m['max_hp'],m['block'],not m['is_gone'])
        if m['current_hp']==0:
            if f.state.vector[edition.START]==edition.MARKER:
                assert not phys['powers'].get('POISON',0)
            continue
        effects={p['id']:p['amount'] for p in m['powers']}
        for real,key in (('Poison','POISON'),('Weakened','WEAK'),('Strength','STRENGTH'),('Shackled','SHACKLED')):
            assert effects.get(real,0)==phys['powers'].get(key,0),(real,effects,phys)
    if row['page']=='NONE':
        for name,cards in zip(('hand','discard','draw','exhaust'),[*s['piles'][:3],s['exhaust']]):
            observed=[(c[0],c[1]) for c in row[name]]
            assert observed==[(s['names'][v[0]-1],v[2]) for v in cards],name
            if identities is not None:
                for native,c in zip(row[name],cards):
                    assert identities.setdefault(native[2],c[1])==c[1]
    elif row['page']=='HAND_SELECT':
        layout=e._raw.hand_order
        hand=s['piles'][0]
        for order,real in ((layout.remaining,row['screen_state']['hand']),(layout.selected,row['screen_state']['selected'])):
            assert len(order)==len(real)
            for k,n in zip(order,real):
                c=hand[k]
                assert (s['names'][c[0]-1],c[2])==(n['id'],n['upgrades'])
                if identities is not None:assert identities.setdefault(n['uuid'],c[1])==c[1]
    for k in ('ai','card','shuffle'):
        assert raw[k]==list(map(int,row['hidden'][k])),(k,raw[k],row['hidden'][k])
    expected=menu(f,row)
    if row['page']=='HAND_SELECT':
        expected=list(range(110,110+len(row['screen_state']['hand'])))
        if row['screen_state']['selected']:
            assert 'confirm' in row['rights']
            expected.extend([172,179])
        else:
            assert len(row['choices'])==len(expected)
    if expected is not None:assert expected==legal(f),(expected,legal(f))
    return dict(hp=row['hp'],energy=row['energy'],object_hp=hp,menu=legal(f),native_direct_menu_checked=expected is not None)
def branch(e,s,f,label):
    path=edition.HERE/('RETAIL_'+label+'.json');doc=campaign.read(path)
    assert doc['source']==RETAIL and doc['seed']==6967949284902067607 and doc['status']=='settled'
    identities={}
    results=[compare(e,f,doc['rows'][1],identities)]
    for act,row in zip(SCRIPTS[label],doc['rows'][2:],strict=True):
        after=step(s,f,act)
        checks=edition.checks.audit_transition(f,act,after)
        assert not checks,checks
        results.append(compare(e,after,row,identities));f=after
    if label.startswith('target'):
        before,after=results[-2]['object_hp'],results[-1]['object_hp']
        assert [i for i,(b,a) in enumerate(zip(before,after)) if a!=b]==[int(label[6:])]
        assert sum(before)-sum(after)==6
    return dict(label=label,actions=SCRIPTS[label],native_sha256=campaign.sha(path),boundaries=results)
def run():
    book=campaign.read(original.HERE/'CASE_2069.json');old=source.HERE/'ROUTE.json.gz'
    actions=json.loads(gzip.decompress(old.read_bytes()))['actions']
    e,s,f=replay(edition,book['job'],actions[:-1])
    firstdoc=campaign.read(edition.HERE/'RETAIL_apparition.json')
    before=compare(e,f,firstdoc['rows'][0]);after=step(s,f,170)
    assert not edition.checks.audit_transition(f,170,after)
    records=[fork_test(branch,e,s,after,label) for label in SCRIPTS]
    result=dict(signature=edition.interface_signature().state_sha256,seed=book['job']['seed'],index=2069,action_number=627,
        before=before,first_to_last_actions=sorted(v['actions'][0] for v in records[:6]),targeted_strike_original_indices=[1,4,5],
        registered_prefix_sha256=campaign.sha(old),branches=records)
    campaign.write(edition.HERE/'PAIRED_2069.json',result)
    print('Original branches checked',len(records))
if __name__=='__main__':run()
