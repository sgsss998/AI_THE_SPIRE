"""Validate the paired retail matrix, the original Gym prefix and the independently recorded later battle stop."""
import gzip,json
from . import source,augment_edition as edition
root=source.HERE;files=source.files
def run():
    sign=edition.interface_signature().state_sha256;d=root/'replays'/sign;i=7054
    paths=[root/n for n in ('augment.py','augment_edition.py','augment_original.py','AugmentMatrix.java','augment_matrix_peer.py','augment_pairs.py','source.py','position.py','natural.py','publish_augment.py','ORIGINS.json','CASE_7054.json','POSITION_7054.json','AUGMENT_PAIRED.json','AUGMENT_MATRIX.tsv.gz')]
    paths+=[root.parents[1]/name for name in edition.FILES]
    paths+=[root.parent/n for n in ('event_deck_selection/EventPosition.java','registered_permanent_transforms/TransformWatch.java','registered_permanent_transforms/peer.py')]
    p=files.read(root/'AUGMENT_PAIRED.json');n=files.read(d/f'NATURAL_{i}.json');g=files.read(d/f'GYM_{i}.json');r=d/f'ROUTE_{i}.json.gz'
    assert p['signature']==n['signature']==g['signature']==sign and not n['counts'] and not n['first_gaps']
    assert p['matrix']==files.sha(root/'AUGMENT_MATRIX.tsv.gz') and p['ordered_pairs']==462 and len(p['physical'])==22
    assert g['route']==n['route']==files.sha(r) and json.loads(gzip.decompress(r.read_bytes()))['determinism']['matched'] and not g['ending'] and g['later_stop']['step']>g['retained_prefix']
    for mode,b in p['branches'].items():
        f=root/f'AUGMENT_{mode}.json';paths.append(f);assert files.sha(f)==b['original']
    paths+=[d/f'NATURAL_{i}.json',d/f'GYM_{i}.json',r];out=root/'PUBLISH_AUGMENT.json'
    files.write(out,dict(signature=sign,parent=source.parent.interface_signature().state_sha256,physical=22,branches=len(p['branches']),snapshots=sum(len(b['frames']) for b in p['branches'].values()),original_and_model_ordered_pairs=p['ordered_pairs'],original_prefix=g['retained_prefix'],public_steps=g['steps'],later_stop=g['later_stop'],files={str(f.resolve().relative_to(root.parents[1])):files.sha(f) for f in paths}))
    print(sign,files.sha(out),g['steps'],flush=True)
if __name__=='__main__':run()
