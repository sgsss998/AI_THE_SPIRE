from collections import defaultdict
from . import source

def run():
    groups=defaultdict(list);detail=defaultdict(list);out=[]
    for i,(_,route,row) in source.register().items():
        c=source.campaign.read(source.HERE/'cases'/f'{i}.json')
        pre=c['before']['rows']['rows'];post=c['after']['rows']['rows'];ids={m['id'] for m in post}
        public_names={z[1] for z in source.public(route['stop']['before'])+source.public(route['stop']['after'])}
        fresh=[j for j,(b,a) in enumerate(zip(pre,post)) if b['id']==a['id'] and b['hp']>0 and not a['hp']]
        if any('LOUSE' in post[j]['id'] for j in fresh):
            group='louse_death';now=[j for j in fresh if 'LOUSE' in post[j]['id']]
            if all(pre[j]['powers'].get('CURL_UP',0)>0 and not pre[j]['block'] and post[j]['block']==pre[j]['powers']['CURL_UP'] for j in now):
                kind='curl_after_potion' if 70<=c['last']<100 else 'curl_after_direct_attack'
            elif any(pre[j]['powers'].get('CHOKED') and pre[j]['block'] for j in now):kind='choke_after_block'
            elif any(r[0]=='GREMLIN_HORN' for r in c['before']['relics']):kind='gremlin_horn_draw_or_energy'
            else:kind='other'
            detail[kind].append(i)
        elif ('SLIME_BOSS' in public_names or 'SLIME_BOSS' in ids or ('INVALID = 0' in ids and any('SLIME' in name for name in ids)) or (len(post)>=2 and ids=={'ACID_SLIME_M'})):group='slime_splits'
        elif 'FUNGI_BEAST' in ids:group='fungi'
        elif ids<={'ACID_SLIME_S','SPIKE_SLIME_S'}:group='small_slime_group'
        elif 'GREMLIN_WIZARD' in ids or 'SNEAKY_GREMLIN' in ids:group='gremlin_gang'
        elif 'BYRD' in ids:group='byrds'
        elif 'GREMLIN_NOB' in ids:group='nob_and_taskmaster'
        elif 'THE_COLLECTOR' in ids:group='collector_torchheads'
        elif 'ROMEO' in ids:group='masked_bandits'
        else:raise ValueError((i,ids))
        groups[group].append(i)
        out.append(dict(index=i,seed=row['seed'],floor=row['floor'],action=c['last'],before_packet=c['before']['packet'],after_packet=c['after']['packet'],
            source=c['route'],case=source.campaign.sha(source.HERE/'cases'/f'{i}.json'),physical_roster=[r['id'] for r in post],newly_dead=fresh,group=group))
    assert sum(map(len,groups.values()))==30 and len(groups['louse_death'])==12
    source.campaign.write(source.HERE/'CLASSIFICATION.json',dict(parent=source.parent.interface_signature().state_sha256,registered=170,source=source.campaign.sha(source.recheck.HERE/'RECHECK.json'),
        targeted=30,groups=groups,louse=detail,rows=out))
    print(groups,detail,flush=True)
if __name__=='__main__':run()
