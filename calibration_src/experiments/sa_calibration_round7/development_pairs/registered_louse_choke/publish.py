"""Lock local original and simulated receipts, the universal rules, and registered source traces."""
from . import source,edition,core_entry
def run():
    h=source.HERE;c=source.campaign;sig=edition.interface_signature().state_sha256
    old=h.parent/'registered_enemy_exits'
    deps=[old/'FILES.json',old/'CLASSIFICATION.json',old/'source.py',old/'edition.py',old/'session.py',old/'original.py',h.parent/'act_two_registered_grids'/'paired.py',
        h.parent/'event_deck_selection'/'live.py',h.parent/'registered_looter_bowl'/'capture.cpp',h.parent/'registered_looter_bowl'/'capture.py']
    for i in source.TARGETS:
        z=c.read(h/f'SOURCE_{i}.json');inp=old/'cases'/f'{i}.json'
        assert z['source']==c.sha(inp);deps.append(inp)
        pair=c.read(h/f'PAIR_{i}.json');r=c.read(h/'routes'/f'{i}.json');end=c.read(h/f'ROOM_END_{i}.json')
        assert sig==pair['signature']==r['signature']==end['signature'] and pair['source']==c.sha(h/f'RETAIL_{i}.json')
        assert r['archive']==c.sha(h/'routes'/f'{i}.json.gz') and r['continued'] and r['repeat']['matched']
    for i in source.CHOKE:
        assert c.read(h/f'LOOT_PAIR_{i}.json')['edition']==sig
    assert c.read(h/'VICTORY_MODEL.json')['edition']==sig
    for f in list(h.glob('RETAIL*.json'))+[f for f in h.glob('LOOT_*.json') if not f.name.startswith('LOOT_PAIR_')]:
        d=c.read(f)
        for name,digest in d['fixture_sources'].items():assert c.sha(h/name)==digest
        p='reward_peer.py' if 'LootRng.java' in d['fixture_sources'] else 'peer.py'
        assert c.sha(h/p)==d['peer']
    for rel in core_entry.FILES:
        if not rel.startswith('development_pairs/registered_louse_choke/'):deps.append(c.HERE/rel)
    paths={q.relative_to(h).as_posix():c.sha(q) for q in sorted(h.rglob('*')) if q.is_file() and q.name!='FILES.json' and '__pycache__' not in q.parts}
    dependencies={q.relative_to(c.HERE).as_posix():c.sha(q) for q in sorted(set(deps))}
    c.write(h/'FILES.json',dict(parent=source.parent.interface_signature().state_sha256,signature=sig,core=core_entry.interface_signature().state_sha256,
        core_geometry=[3430,224],geometry=[3652,224],interface=core_entry.__name__+'.wrap',files=paths,dependencies=dependencies))
    assert all(c.sha(h/k)==v for k,v in paths.items()) and all(c.sha(c.HERE/k)==v for k,v in dependencies.items())
    print(len(paths),len(dependencies),sig,c.sha(h/'FILES.json'))
if __name__=='__main__':run()
