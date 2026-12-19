"""Check the original and later Duplicator scenes and their public slot-by-slot receipts."""
import gzip,json
from . import source,duplicate_edition as edition,combined
root=source.HERE;files=source.files
def run():
    sign=edition.interface_signature().state_sha256;joint=combined.interface_signature().state_sha256
    paths=[root/n for n in ('duplicate.py','duplicate_edition.py','duplicate_original.py','duplicate_later_original.py','duplicate_pairs.py','combined.py','source.py','position.py','later_duplicate.py','natural.py','publish_duplicate.py','CASE_2687.json','POSITION_2687.json','LATER_DUPLICATOR_9734.json','ASTRO_9734_consume-bottle.json','DUPLICATE_PAIRED.json','LATER_DUPLICATE_PAIRED.json')]
    paths+=[root.parents[1]/name for name in edition.FILES]
    paths+=[root.parent/n for n in ('registered_duplicator/peer.py','event_deck_selection/EventPosition.java')]
    results=[]
    for i,tag,paired,form in ((2687,sign,'DUPLICATE_PAIRED.json','DUPLICATE_{}.json'),(9734,joint,'LATER_DUPLICATE_PAIRED.json','DUPLICATE_9734_{}.json')):
        pair=files.read(root/paired);assert pair['signature']==tag and len(pair['physical'])==(30 if i==2687 else 25)
        for label,g in pair['branches'].items():
            f=root/form.format(label);paths.append(f);assert files.sha(f)==g['native']
        d=root/'replays'/tag;n=files.read(d/f'NATURAL_{i}.json');gym=files.read(d/f'GYM_{i}.json');rt=d/f'ROUTE_{i}.json.gz'
        assert gym['signature']==tag==n['signature'] and gym['route']==n['route']==files.sha(rt) and not n['first_gaps'] and not n['counts'] and json.loads(gzip.decompress(rt.read_bytes()))['determinism']['matched']
        paths+=[rt,d/f'NATURAL_{i}.json',d/f'GYM_{i}.json']
        results.append(dict(index=i,physical=len(pair['physical']),branches=len(pair['branches']),snapshots=sum(len(p['states']) for p in pair['branches'].values()),public_steps=gym['steps'],ending=gym['ending'],later_stop=gym['later_stop']))
    out=root/'PUBLISH_DUPLICATE.json';files.write(out,dict(signature=sign,combined=joint,parent=source.parent.interface_signature().state_sha256,rows=results,files={str(f.resolve().relative_to(root.parents[1])):files.sha(f) for f in paths}))
    print(sign,files.sha(out),[(r['index'],r['public_steps'],r['ending']) for r in results],flush=True)
if __name__=='__main__':run()
