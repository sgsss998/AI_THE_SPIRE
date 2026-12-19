from collections import Counter,defaultdict
from . import survey
from ...death_family import session as battle
from ...shop_range.audit import POT

def collect():
    registered=survey.campaign.read(survey.HERE/'REGISTERED.json');cases=[];groups=defaultdict(list);rosters=defaultdict(list)
    for i in registered['flagged']:
        r=survey.campaign.read(survey.HERE/'cases'/f'{i}.json')
        latest=r['frames'][-1];w=latest['after']['rows'];deaths=r['casualty_history'];mons=r['roster']
        corpse=[m for m in w['rows'] if not m['targetable'] and not m['hp'] and m['max']>0]
        blocked=[m for m in corpse if 'LOUSE' in m['id'] and m['block']>0]
        menu=survey.HERE/f'MENU-{i}.json'
        if w['input']==2:kind='pending_'+survey.campaign.read(menu)[-1]['selection']['task_name'].lower()
        elif any(m['powers'].get('CORPSE_EXPLOSION') for m in corpse):kind='corpse_explosion'
        elif blocked:kind='choke_with_existing_block' if any(m['powers'].get('CHOKED') for m in blocked) and not any(h['powers_before'][battle.STATUS['CURL_UP']-10]>0 for h in deaths) else 'curl_after_hit'
        elif any(m['powers'].get('ANGRY') for m in corpse):kind='angry_gremlin'
        elif 'INVALID = 0' in mons and any('SLIME' in m for m in mons):kind='slime_boss_descendants'
        elif set(mons)=={'POINTY','ROMEO','BEAR'}:kind='masked_bandits'
        elif any(m['powers'].get('SPORE_CLOUD') for m in corpse):kind='fungal_spores'
        elif any('LOUSE' in m['id'] for m in corpse):kind='other_louse_death'
        else:kind='other_'+'_'.join(sorted(set(mons)))
        groups[kind].append(i);rosters[','.join(mons)].append(i)
        cases.append(dict(index=i,seed=r['job']['seed'],floor=r['floor'],strategy=r['job']['strategy'],action=r['action'],physical_roster=mons,
                          input=w['input'],dead_at_boundary=corpse,latest_closing_actor_steps=deaths,
                          primary_group=kind,source_trace=r['source_trace']))
    def describe(groups):
        return sorted([dict(cause=k,count=len(ids),indices=ids,seeds=[c['seed'] for c in cases if c['index'] in ids])
                      for k,ids in groups.items()],key=lambda x:(-x['count'],x['cause']))
    assert len(cases)==len(set(c['seed'] for c in cases))==77 and len(cases)==sum(map(len,groups.values()))
    survey.campaign.write(survey.HERE/'GROUPS.json',dict(previously_flagged_completed_at_registration=registered['completed'],death_boundaries=len(cases),
        distinction='Counts apply only to completed, previously flagged development rows; primary groups are disjoint. In a hand menu, the causal casualty may precede the last command.',
        groups=describe(groups),physical_encounters=describe(rosters),cases=cases))
    print([(k,len(v)) for k,v in groups.items()])
if __name__=='__main__':collect()
