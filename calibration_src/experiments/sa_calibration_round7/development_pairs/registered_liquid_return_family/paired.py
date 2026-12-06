"""Match every action, card UUID and relevant world state in the original potion decision."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from silent_env.observation import schema
from experiments.ordinary_reward_hooks193.audit import RETAIL
from ..registered_enemy_exits import original as cards
from ..registered_slime_split_family.paired import menu as combat_menu
from ..following_combat.capture import replay,step
from . import source,session,edition

NATIVE={'FAT_GREMLIN':'GremlinFat','MAD_GREMLIN':'GremlinWarrior','SNEAKY_GREMLIN':'GremlinThief','GREMLIN_WIZARD':'GremlinWizard',
        'ACID_SLIME_S':'AcidSlime_S','SPIKE_SLIME_S':'SpikeSlime_S','SPIKE_SLIME_M':'SpikeSlime_M','RED_LOUSE':'FuzzyLouseNormal','LOOTER':'Looter'}
INTENT={id+1:name for name,id in schema()['enums']['Intent'].items()}
RELIC={name:code for code,name in cards.REL.items()}
def norm(k):return {'WEAKENED':'WEAK'}.get(k.upper().replace(' ','').replace('_',''),k.upper().replace(' ','').replace('_',''))
def compare(e,f,r,lookup,initial):
    b=source.snapshot(e,f);v=f.state.vector
    actual={};expected={};w=r['witness']
    def compare_key(key,model,native):actual[key]=model;expected[key]=native
    if r['screen']=='GRID':
        grid=r['menu'];assert grid['num_cards']==1 and not any(grid[k] for k in ('any_number','confirm_up','for_transform','for_upgrade','for_purge'))
        assert 'choose' in r['rights'] and not set(r['rights'])&{'play','end','potion','skip','cancel','confirm'}
        assert [a['uuid'] for a in grid['cards']]==[a[0] for a in w['discard']]
        rights=list(range(110,110+len(grid['cards'])))
    else:rights=combat_menu(r['wire'])
    compare_key('all_actions',b['public'],rights)
    compare_key('action_gaps',list(f.action_gaps),[])
    compare_key('policy_mask_matches',f.supported_actions==f.policy_mask,True)
    compare_key('resources',list(v[:5])+[v[900],v[901],v[902]+1],[r['hp'],r['maximum'],r['gold'],r['floor'],r['act'],r['player']['block'],r['player']['energy'],r['turn']])
    compare_key('relics',[[cards.paired.native_relic(RELIC[k]),int(n)-1] for k,n in b['relics']],r['held'])
    compare_key('belt',[cards.paired.source.POTIONS.get(i,'Potion Slot') for i in v[17:17+int(v[16])]],w['belt'])
    compare_key('powers',{norm(k[7:]):n for k,n in b['player'].items() if k.startswith('status_')},{norm(k):n for k,n in w['powers'].items()})
    for k in ('ai','shuffle','card'):compare_key(k,b['hidden'][k],list(map(int,w[k])))
    rows=[x for x in session.battle.r3.ordinary.rows(v) if x[0]]
    def actor(row):
        name,*rest=row
        return (NATIVE[session.IDS[name]],*rest[:3],bool(row[6]),INTENT.get(row[7]),int(row[8]),int(row[9]),
                {norm(k):row[off] for k,off in session.battle.STATUS.items() if row[off]})
    def native(m):
        gone=m['is_gone']
        # Engine/UI may retain the last animation on a corpse. Only living intents can execute.
        dmg=max(m['move_adjusted_damage'],0) if not gone else 0
        return (m['id'],m['current_hp'],m['max_hp'],m['block'],not gone,m['intent'] if not gone else None,dmg,
                m['move_hits'] if dmg else 0,{norm(x['id']):x['amount'] for x in m['powers']})
    compare_key('enemy_slots',[actor(z) for z in rows],[native(z) for z in r['actors']])
    for k,pile in zip(('hand','discard','draw','exhaust'),[*b['piles'][:3],b['exhaust']],strict=True):
        native_cards=[];model_cards=[]
        for idx,z in enumerate(w[k]):
            uid,face,up,cost,free=z
            if initial:
                assert uid not in lookup and pile[idx][1] not in lookup.values()
                lookup[uid]=pile[idx][1]
            native_cards.append((lookup.get(uid),face,up,cost,free))
        for c in pile:model_cards.append((c[1],b['names'][c[0]-1],c[2],-2 if c[4]==-3 else c[4],bool(c[5])))
        compare_key(k,model_cards,native_cards)
    return {k:dict(sim=actual[k],original=expected[k]) for k in actual if actual[k]!=expected[k]},rights

def check(task):
    i,j=task;h=source.HERE;case=source.files.read(h/f'CASE_{i}.json')
    k=(case['actions'][1]-110 if j is None else j)
    path=h/f'RETAIL_{i}_{k}.json';doc=source.files.read(path)
    assert doc['status']=='settled' and doc['source']==RETAIL and doc['case']==source.files.sha(h/f'CASE_{i}.json') and doc['peer']==source.files.sha(h/'peer.py')
    job,old=source.original.registration(source.original.FOLDER/f'{i:04}.json.gz')
    e,s,f=replay(edition,job,old['actions'][:-2]);lookup={};checks=[]
    for idx,r in enumerate(doc['rows']):
        if idx:
            a=case['actions'][0] if idx==1 else 110+k
            assert f.supported_actions[a]
            new=step(s,f,a)
            assert not edition.checks.audit_transition(f,a,new)
            f=new
        assert not edition.checks.audit_frame(f)
        diffs,menu=compare(e,f,r,lookup,idx==0)
        checks.append(dict(step=f.engine_steps,page=f.page,real=r['screen'],differences=diffs,all_original_actions=menu))
    sig=edition.interface_signature().state_sha256;folder=h/'paired'/sig;folder.mkdir(parents=True,exist_ok=True)
    source.files.write(folder/f'{i}_{k}.json',dict(index=i,chosen=k,signature=sig,original=source.files.sha(path),uuid_to_instance=lookup,states=checks))
    return i,k,[list(r['differences']) for r in checks]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cases',nargs='+');p.add_argument('--workers',type=int,default=2);args=p.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        for r in pool.map(check,[(int(x.split(':')[0]),int(x.split(':')[1]) if ':' in x else None) for x in args.cases]):print(r,flush=True)
