from . import source,edition,core_entry

def run():
    c=source.campaign;h=source.HERE;signature=edition.interface_signature().state_sha256
    for i in source.CASES:
        natural=c.read(h/f'NATURAL_{i}.json');pairs=c.read(h/f'PAIRED_{i}.json')
        assert natural['signature']==pairs['signature']==signature
        assert c.sha(h/f'ROUTE_{i}.json.gz')==natural['archive']
        for key,branch in pairs['original'].items():
            assert branch['retail']==c.sha(h/f'RETAIL_{i}_{key}.json')
        if i!=2505:assert c.read(h/f'NEXT_{i}.json')['signature']==signature
    assert c.read(h/'NEGATIVE.json')['signature']==signature
    deps={k:c.sha(c.HERE/k) for k in core_entry.FILES if not k.startswith('development_pairs/registered_boss_relic_offers/')}
    for f in [h.parent/'registered_stage_calibration'/'edition.py',h.parent/'event_deck_selection'/'live.py',
              h.parent/'following_combat'/'capture.py',h.parent/'bowl_doll_followups'/'paired.py',h.parent/'act_two_registered_grids'/'paired.py',
              h.parent/'combined_hand_and_sear'/'campaign.py',h.parent/'registered_reward_population'/'survey.py',
              *(source.SOURCE/'cases'/f'{i}.json' for i in source.CASES)]:
        deps[str(f.relative_to(c.HERE))]=c.sha(f)
    files={p.name:c.sha(p) for p in sorted(h.iterdir()) if p.is_file() and p.name!='FILES.json'}
    c.write(h/'FILES.json',dict(parent=source.previous.interface_signature().state_sha256,geometry=[3652,224],core_geometry=[3430,224],
        interface=core_entry.__name__+'.wrap',core=core_entry.interface_signature().state_sha256,signature=signature,files=files,dependencies=deps))
    doc=c.read(h/'FILES.json')
    assert all(c.sha(h/name)==v for name,v in doc['files'].items())
    assert all(c.sha(c.HERE/name)==v for name,v in doc['dependencies'].items())
    print(len(files),len(deps),signature,c.sha(h/'FILES.json'),flush=True)
if __name__=='__main__':run()
