"""Record which permanent UUIDs the Drug Dealer actually accepts when the deck contains a bottled Backflip."""
import gzip,json,sys
from .position import load,HERE
from ..event_deck_selection import live
from ... import campaign as files
def run(mode):
    i=7054;q=load(i);v=q['before'];c=files.read(HERE/f'CASE_{i}.json')
    pos={'matrix':[19,20],'curse':[20,19],'bottle':[15,2],'duplicates':[2,1]}[mode]
    classes={r['id']:r['cls'] for r in files.read(HERE.parent/'registered_bandit_mask_loot/ORIGINAL_HOOKS.json')['relics'].values()}
    cfg=dict(seed=str(q['job']['seed']),stats=v['stats'],keys=v['keys'],belt=v['belt'],held=[[classes[k],n+1] for k,n in v['held']],deck=[c[:2] for c in v['master']],refs=v['refs'],rng=list(map(str,v['rng'])),event='city.DrugDealer',kind='AUGMENTER',option=c['prefix'][-1]-110,pos=pos,discard=None,final_size=len(v['master']))
    def setup(root,display):
        if mode=='matrix':(root/'exhaustive').touch()
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan'),'-Dr7.transform.watch='+str(root/'transforms'),'-Dr7.transform.floor='+str(int(cfg['stats'][3]))]
    common=HERE.parent/'registered_permanent_transforms'
    out=live.run(q['job']['seed'],f'augmenter-7054-{mode}',[HERE.parent/'event_deck_selection/EventPosition.java',common/'TransformWatch.java',*([HERE/'AugmentMatrix.java'] if mode=='matrix' else [])],HERE/'augment_matrix_peer.py' if mode=='matrix' else common/'peer.py',setup)
    rows=out['rows'];grid=next(r for r in rows if r['screen']=='GRID');a=rows[0];end=rows[-1]
    assert end['screen']=='EVENT' and end['options']==['leave']
    uuids=[a['deck'][p][0] for p in pos];assert [r['uuid'] for r in out['trace'] if r['phase']=='before']==uuids
    assert end['deck'][:-2]==[c for j,c in enumerate(a['deck']) if j not in pos]
    assert all(row['uses_misc_rng'] for row in out['trace']) and len(out['trace'])==4
    out.update(index=i,position_hash=files.sha(HERE/f'POSITION_{i}.json'),selected=pos,physical=grid['shown'])
    if mode=='matrix':
        lines=out.pop('matrix');n=len(grid['shown']);assert len(lines)==n*(n-1)
        table=HERE/'AUGMENT_MATRIX.tsv.gz';table.write_bytes(gzip.compress(('\n'.join(lines)+'\n').encode(),mtime=0));out.update(matrix=files.sha(table),orders=len(lines))
    files.write(HERE/f'AUGMENT_{mode}.json',out);print(mode,grid['shown'],pos,[c[1:] for c in end['deck'][-2:]],flush=True)
if __name__=='__main__':
    for k in sys.argv[1:] or ('curse','duplicates'):run(k)
