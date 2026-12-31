from . import source,core_entry,edition,original
def run():
    c=source.campaign;h=source.HERE;sig=edition.interface_signature().state_sha256
    for n in ('PAIRED','NEGATIVE','NATURAL','REMAINING_REWARD'):assert c.read(h/(n+'.json'))['signature']==sig
    natural=c.read(h/'NATURAL.json');assert natural['archive']==c.sha(h/'ROUTE.json.gz')
    paired=c.read(h/'PAIRED.json');assert paired['source']==c.sha(h/'SOURCE.json')
    for k in original.SCRIPTS:
        f=h/f'RETAIL_{k}.json';d=c.read(f);assert c.sha(f)==paired['paths'][k]['sha']
        assert d['source_input']==c.sha(h/'SOURCE.json') and d['peer']==c.sha(h/'peer.py')
        assert d['fixture_sources']=={j.name:c.sha(j) for j in (h/'WheelTrace.java',h.parent/'event_deck_selection'/'EventPosition.java')}
    dependencies={k:c.sha(c.HERE/k) for k in core_entry.FILES if not k.startswith('development_pairs/registered_wheel_removal/')}
    for rel in ['registered_boss_relic_offers/FILES.json','registered_boss_relic_offers/source.py','registered_boss_relic_offers/NATURAL_4151.json','registered_boss_relic_offers/ROUTE_4151.json.gz','registered_boss_relic_offers/NEXT_4151.json',
        'registered_bandit_mask_loot/ORIGINAL_HOOKS.json','event_deck_selection/EventPosition.java','event_deck_selection/live.py','combined_hand_and_sear/campaign.py','act_two_registered_grids/paired.py','following_combat/capture.py']:
        f=h.parent/rel;dependencies[str(f.relative_to(c.HERE))]=c.sha(f)
    files={f.name:c.sha(f) for f in sorted(h.iterdir()) if f.is_file() and f.name!='FILES.json'}
    c.write(h/'FILES.json',dict(parent=source.previous.interface_signature().state_sha256,core=core_entry.interface_signature().state_sha256,
        interface=core_entry.__name__+'.wrap',geometry=[3652,224],core_geometry=[3430,224],signature=sig,files=files,dependencies=dependencies))
    out=c.read(h/'FILES.json')
    assert all(c.sha(h/k)==v for k,v in out['files'].items()) and all(c.sha(c.HERE/k)==v for k,v in out['dependencies'].items())
    print(len(files),len(dependencies),sig,c.sha(h/'FILES.json'),flush=True)
if __name__=='__main__':run()
