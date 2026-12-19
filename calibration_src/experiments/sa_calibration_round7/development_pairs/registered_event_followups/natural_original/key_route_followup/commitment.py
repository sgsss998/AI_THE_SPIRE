"""Distinguish the retail flag from the settled outcome of an actual linked sapphire claim."""


def linked_claim(row):
    before=row['before'];after=row['after'];g=before['raw']['game_state'];n=after['raw']['game_state']
    if before['session']!=after['session'] or before['sequence']>=after['sequence']:return None
    if (g['seed'],g['floor'],g['room_type'])!=(n['seed'],n['floor'],n['room_type']):return None
    if (g['screen_type'],n['screen_type'])!=('COMBAT_REWARD','COMBAT_REWARD'):return None
    if g['room_type']!='TreasureRoom' or g['floor']!=9 or n['screen_state'].get('rewards')!=[]:return None
    offered=g['screen_state'].get('rewards',[]);choices=g.get('choice_list')
    if len(offered)!=2 or choices!=['relic','sapphire_key'] or row['command']!='choose 1':return None
    relic,key=offered
    if relic['reward_type']!='RELIC' or key['reward_type']!='SAPPHIRE_KEY':return None
    link=key.get('link',{}).get('id')
    if not link or link!=relic['relic']['id'] or link in [r['id'] for r in n['relics']]:return None
    return dict(session=before['session'],seed=n['seed'],claim_capture=after['raw_hash'],linked_relic=link)


def explain(raw_flag,pending,snap):
    """A release-facing audit view. The actual flag and the independently confirmed claim both survive."""
    valid=bool(pending and pending['session']==snap['session'] and pending['seed']==snap['raw']['game_state']['seed'])
    return dict(raw_held=raw_flag,pending=valid and not raw_flag,settled_entitlement=raw_flag or valid)
