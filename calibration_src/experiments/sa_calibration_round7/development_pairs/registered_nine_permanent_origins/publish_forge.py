"""Independently verify the public Blacksmith evidence, including every physical upgrade and the real terminal runs."""
from pathlib import Path
import gzip,json
from . import source,forge_edition as edition
root=source.HERE;files=source.files
def run():
    sign=edition.interface_signature().state_sha256;folder=root/'replays'/sign
    records=[];paths=[root/n for n in ('forge.py','forge_edition.py','source.py','position.py','forge_original.py','UpgradeTrace.java','forge_pairs.py','natural.py','publish_forge.py','ORIGINS.json')]
    for name in edition.FILES:paths.append(root.parents[1]/name)
    paths+=[root.parent/n for n in ('event_deck_selection/EventPosition.java','registered_shrine_upgrade/peer.py','registered_shrine_upgrade/paired.py')]
    for i,count in ((6831,21),(8288,18)):
        c=files.read(root/f'CASE_{i}.json');pair=files.read(root/f'FORGE_PAIRED_{i}.json');n=files.read(folder/f'NATURAL_{i}.json');g=files.read(folder/f'GYM_{i}.json')
        assert pair['sig']==sign==n['signature']==g['signature'] and n['reason']==g['ending']=='loss' and not n['counts'] and not n['incomplete'] and not n['first_gaps'] and g['later_stop'] is None
        route=folder/f'ROUTE_{i}.json.gz';assert files.sha(route)==n['route']==g['route']
        r=json.loads(gzip.decompress(route.read_bytes()));assert r['actions'][:len(c['prefix'])]==c['prefix'] and r['determinism']['matched']
        for label in ('retain','drop'):
            p=root/f'FORGE_{i}_{label}.json';q=files.read(p)
            assert q['status']=='settled' and q['physical_positions']==pair['every_occurrence'] and len(pair['every_occurrence'])==count and pair['groups'][label]['original']==files.sha(p)
            paths.append(p)
        records.append(dict(index=i,physical=count,branches=2,paired_snapshots=sum(len(g['rows']) for g in pair['groups'].values()),ending=g['ending'],gym_steps=g['steps']))
        paths+=[root/f'CASE_{i}.json',root/f'POSITION_{i}.json',root/f'FORGE_PAIRED_{i}.json',route,folder/f'NATURAL_{i}.json',folder/f'GYM_{i}.json']
    files.write(root/'PUBLISH_FORGE.json',dict(signature=sign,parent=source.parent.interface_signature().state_sha256,rows=records,files={str(p.resolve().relative_to(root.parents[1])):files.sha(p) for p in paths}))
    print(sign,files.sha(root/'PUBLISH_FORGE.json'),records,flush=True)
if __name__=='__main__':run()
