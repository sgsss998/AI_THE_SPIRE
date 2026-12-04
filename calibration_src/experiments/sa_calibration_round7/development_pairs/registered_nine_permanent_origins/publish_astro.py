"""Verify every original ordered triple, the public UI and full independent walks; retain later stops verbatim."""
import gzip,json
from . import source,astro_edition as edition
root=source.HERE;files=source.files
def run():
    sign=edition.interface_signature().state_sha256;d=root/'replays'/sign
    paths=[root/n for n in ('astro.py','astro_edition.py','astro_original.py','astro_peer.py','AstroRoom.inc','AstroBottle.java','astro_pairs.py','source.py','position.py','natural.py','publish_astro.py','ORIGINS.json')]
    paths+=[root.parents[1]/n for n in edition.FILES]
    paths+=[root.parent/n for n in ('event_deck_selection/EventPosition.java','registered_permanent_grids/AstroRng.java','registered_permanent_grids/AstroMatrix.java')]
    summary=[]
    for i,expected in ((4760,6840),(9734,7980),(9980,10626)):
        pair=files.read(root/f'ASTRO_PAIRED_{i}.json');n=files.read(d/f'NATURAL_{i}.json');gym=files.read(d/f'GYM_{i}.json');rt=d/f'ROUTE_{i}.json.gz';r=json.loads(gzip.decompress(rt.read_bytes()))
        assert pair['signature']==n['signature']==gym['signature']==sign and n['first_gaps']==[] and not n['counts'] and r['determinism']['matched']
        assert gym['route']==n['route']==files.sha(rt) and pair['ordered_triples']==expected
        matrix=root/f'ASTRO_{i}_MATRIX.tsv.gz';assert files.sha(matrix)==pair['matrix']
        for branch,checked in pair['pairs'].items():
            real=root/f'ASTRO_{i}_{branch}.json';assert files.sha(real)==checked['original']
            paths.append(real)
        if i==4760:assert gym['ending']=='loss' and not gym['later_stop']
        else:assert gym['later_stop']['step']>gym['retained_prefix'] and gym['ending'] is None and gym['later_stop']['step']==n['first_partial']['step']
        summary.append(dict(index=i,branches=len(pair['pairs']),states=sum(len(g['frames']) for g in pair['pairs'].values()),physical=len(pair['physical']),ordered_triples=expected,registered_action=gym['retained_prefix'],public_steps=gym['steps'],ending=gym['ending'],later_public_stop=gym['later_stop'],diagnostic_steps=n['steps'],diagnostic_reason=n['reason'],diagnostic_cause=n['cause']))
        paths+=[root/f'CASE_{i}.json',root/f'POSITION_{i}.json',root/f'ASTRO_PAIRED_{i}.json',matrix,rt,d/f'NATURAL_{i}.json',d/f'GYM_{i}.json']
    out=root/'PUBLISH_ASTRO.json';files.write(out,dict(signature=sign,parent=source.parent.interface_signature().state_sha256,rows=summary,files={str(p.resolve().relative_to(root.parents[1])):files.sha(p) for p in paths}))
    print(sign,files.sha(out),[(r['index'],r['ending'],r['public_steps']) for r in summary],flush=True)
if __name__=='__main__':run()
