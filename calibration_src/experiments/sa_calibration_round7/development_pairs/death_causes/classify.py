"""Disjoint primary groups, with overlapping physical properties retained per row."""
from collections import defaultdict
from ...death_family import session as battle
from ... import campaign

def primary(r):
    w=r['last_after']['rows'];mon=w['rows']
    if w['input']==2 and r['selection_active']:return 'pending_'+str(r['selection']).lower()
    dead=[m for m in mon if m['hp']==0 and m['max']>0 and not m['targetable']]
    if any(m['powers'].get('CORPSE_EXPLOSION') for m in dead):return 'corpse_explosion'
    blocked=[m for m in dead if 'LOUSE' in m['id'] and m['block']]
    if blocked:
        causes=[h for h in r['physical_history'] if battle.MONSTERS.get('RED_LOUSE',-2)+1==h['id'] or battle.MONSTERS.get('GREEN_LOUSE',-2)+1==h['id']]
        if any(h['old_row'][3]>0 and h['old_row'][battle.STATUS['CHOKED']] for h in causes):return 'existing_block_choked_louse'
        if any(h['old_row'][battle.STATUS['CURL_UP']]>0 and h['old_row'][3]<h['new_row'][3] for h in causes):return 'new_block_on_lethal_hit'
        return 'louse_retained_block'
    if any(m['powers'].get('ANGRY') for m in dead):return 'angry_gremlin'
    ids=tuple(m['id'] for m in mon)
    if 'INVALID = 0' in ids and any('SLIME' in x for x in ids):return 'slime_boss_descendants'
    if set(ids)=={'POINTY','ROMEO','BEAR'}:return 'masked_bandits'
    if any(m['powers'].get('SPORE_CLOUD') for m in dead):return 'fungal_spores'
    if any('LOUSE' in m['id'] for m in dead):return 'other_louse'
    return 'other_'+'_'.join(sorted(set(ids)))

def report(folder):
    groups=defaultdict(list)
    for i in campaign.read(folder/'REGISTERED.json')['v78']['death']:
        r=campaign.read(folder/'cases'/f'{i}.json');groups[primary(r)].append(dict(index=i,seed=r['seed']))
    results=dict(registered=len(sum(groups.values(),[])),groups={k:v for k,v in sorted(groups.items(),key=lambda x:(-len(x[1]),x[0]))})
    campaign.write(folder/'GROUPS.json',results)
    print({k:len(v) for k,v in results['groups'].items()},flush=True)
