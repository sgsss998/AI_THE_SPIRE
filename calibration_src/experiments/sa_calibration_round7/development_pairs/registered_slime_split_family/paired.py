"""Compare native full legal menus and game data against the signed simulator at each split."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from experiments.ordinary_reward_hooks193.audit import RETAIL
from silent_env.observation import schema
from ..registered_enemy_exits import original as cards
from ..act_four_edits.paired import original_menu
from ..following_combat.capture import replay,step
from . import source, edition, session

def menu(raw):
    actions=set(original_menu(raw))
    g=raw['game_state']
    for j,p in enumerate(g['potions']):
        if p['can_use'] and p['requires_target']:
            actions.discard(70+j)
            actions.update(75+j+5*k for k,m in enumerate(g['combat_state']['monsters']) if m['current_hp']>0 and not m['is_gone'])
    return sorted(actions)

def compare(engine,frame,r):
    b=source.snapshot(engine,frame);v=frame.state.vector
    def norm(k):
        name=''.join(c for c in k.upper() if c.isalnum())
        return {'WEAKENED':'WEAK','CORPSEEXPLOSIONPOWER':'CORPSEEXPLOSION'}.get(name,name)
    model=dict(menu=b['public'], resources=list(v[:5])+[v[900],v[901],v[902]+1])
    game=dict(menu=menu(r['wire']),resources=[r[k] for k in ('hp','maximum','gold','floor','act','block','energy','turn')])
    ids={name:key for key,name in cards.REL.items()}
    model['relics']=[[cards.paired.native_relic(ids[k]),int(n)-1] for k,n in b['relics']]
    game['relics']=r['held']
    for key,pile in zip(('hand','discard','draw','exhaust'),[*b['piles'][:3],b['exhaust']],strict=True):
        model[key]=[(b['names'][c[0]-1],c[2]) for c in pile]
        game[key]=[(c[0],c[1]) for c in r[key]]
    if r['wire']['game_state']['screen_type']=='HAND_SELECT':
        selected=engine._raw.choice_metadata['selection']['selected_original_slots_in_order']
        model['selected']=[model['hand'][i] for i in selected]
        model['hand']=[c for i,c in enumerate(model['hand']) if i not in selected]
        game['selected']=[(c['id'],c['upgrades']) for c in r['wire']['game_state']['screen_state']['selected']]
    model['player_powers']={norm(k[7:]):int(n) for k,n in b['player'].items() if k.startswith('status_')}
    class_data=next(block for block in schema()['base_blocks'] if block['name']=='class')
    retain_index=class_data['offset']+next(i for i,n in enumerate(class_data['fields']) if n['name']=='retain_amount')
    if v[retain_index]:model['player_powers']['RETAINCARDS']=int(v[retain_index])
    game['player_powers']={norm(k):n for k,n in r['powers'].items()}
    for k in ('ai','card','shuffle'):
        model[k]=b['hidden'][k];game[k]=list(map(int,r['hidden'][k]))
    mon={v+1:norm(k) for k,v in schema()['enums']['MonsterId'].items()}
    intent={v+1:k for k,v in schema()['enums']['Intent'].items()}
    model['actors']=[(mon[m[0]],m[1],m[2],m[3],bool(m[6]),intent.get(m[7]),{norm(k):m[i] for k,i in session.battle.STATUS.items() if m[i]})
                     for m in session.ROWS(v) if m[0]]
    # Split is a permanent attribute of live Slime Boss and large slimes, identified by their monster IDs.
    game['actors']=[(norm(m['id']),m['hp'],m['maximum'],m['block'],not m['gone'],m['intent'],
                     {norm(k):v for k,v in m['powers'].items() if k!='Split'}) for m in r['actors']]
    living=[m for m in r['actors'] if not m['gone']]
    assert all(m['powers'].get('Split')==-1 for m in living)
    return {k:dict(sim=model[k],retail=game[k]) for k in game if game[k]!=model[k]}

def check(index):
    path=source.HERE/'menus'/f'RETAIL_{index}.json'
    doc=source.campaign.files.read(path);peer=source.HERE/('retain_peer.py' if index==5691 else 'menu_peer.py')
    assert doc['source']==RETAIL and doc['menu_peer']==source.campaign.files.sha(peer)
    job,old=source.registration(source.FOLDER/f'{index:04}.json.gz');actions=old['actions']
    count=len(doc['rows'])-1
    e,s,f=replay(edition,job,actions[:-count])
    checks=[]
    for n,r in enumerate(doc['rows']):
        if n:
            after=step(s,f,actions[len(actions)-count+n-1])
            assert not edition.checks.audit_transition(f,actions[len(actions)-count+n-1],after)
            f=after
        assert not edition.checks.audit_frame(f)
        checks.append(dict(step=len(actions)-count+n, differences=compare(e,f,r), model_menu=list(source.snapshot(e,f)['public']), gaps=f.action_gaps))
    result=dict(index=index,signature=edition.interface_signature().state_sha256, source=source.campaign.files.sha(path),rows=checks)
    folder=source.HERE/'paired'/result['signature'];folder.mkdir(parents=True,exist_ok=True)
    source.campaign.files.write(folder/f'{index}.json',result)
    return index,[list(r['differences']) for r in checks]

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('indices',nargs='+',type=int);p.add_argument('--workers',type=int,default=2);args=p.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        for result in pool.map(check,args.indices):print(result,flush=True)
