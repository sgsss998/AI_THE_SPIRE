"""Acquire the three different retail Astrolabes from their real chest slots and exhaust original RNG triples."""
import gzip,json,math,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from .position import load,HERE
from ..event_deck_selection import live
from ..bowl_doll_followups import source as item
from ... import campaign as files

PLANS={(4760,'colored'):[13,1,18],(4760,'reverse'):[18,2,13],(9734,'bottled'):[1,1,2,3,4],
       (9734,'consume-bottle'):[12,13,1],(9980,'keep'):[13,1,2],(9980,'discard'):[1,'discard',13,1,2,3]}
def run(i,label):
    q=load(i);c=files.read(HERE/f'CASE_{i}.json');v=q['before'];physical=PLANS[i,label]
    matrix=label in ('colored','bottled','keep')
    cls={c['id']:c['cls'] for c in files.read(HERE.parent/'registered_bandit_mask_loot/ORIGINAL_HOOKS.json')['relics'].values()}
    chest=[item.relic_class(item.REL[int(r['parameters'][0])]) for r in c['before']['choices'] if r['kind_name']=='RELIC']
    cfg=dict(seed=str(q['job']['seed']),stats=v['stats'],keys=v['keys'],belt=v['belt'],held=[[cls[k],n+1] for k,n in v['held']],deck=[c[:2] for c in v['master']],refs=v['refs'],rng=list(map(str,v['rng'])),chest=chest,astrolabe_slot=c['prefix'][-1]-110,choices=physical,exhaustive=matrix,watch_bottle=(i==9734 and label=='consume-bottle'))
    assert all(not m for _,_,m,_ in v['master'])
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        if matrix:(root/'exhaustive').touch()
        return ['-Dspire.r7.eventcards='+str(root/'plan')]
    orig=HERE.parent/'registered_permanent_grids'
    java=(HERE.parent/'event_deck_selection/EventPosition.java').read_text();anchor='        EventRoom room=new EventRoom();';assert java.count(anchor)==1
    with TemporaryDirectory() as tmp:
        file=Path(tmp)/'EventPosition.java';file.write_text(java[:java.index(anchor)]+(HERE/'AstroRoom.inc').read_text())
        out=live.run(q['job']['seed'],f'astro-{i}-{label}',[file,orig/'AstroRng.java',*([HERE/'AstroBottle.java'] if cfg['watch_bottle'] else []),*([orig/'AstroMatrix.java'] if matrix else [])],HERE/'astro_peer.py',setup)
    rows=out['rows'];b=rows[0];f=rows[-1];grid=rows[1];assert f['screen'] in ('CHEST','NONE') and len(f['deck'])==len(b['deck'])
    targets=[r['chose'] for r in rows if r.get('chose') is not None];chosen=[]
    for x in targets:
        if x in chosen:chosen.remove(x)
        else:chosen.append(x)
    assert len(chosen)==3 and all(x[2] not in {y[2] for y in b['deck']} for x in f['deck'][-3:])
    assert f['deck'][:-3]==[card for j,card in enumerate(b['deck']) if j not in chosen]
    for r in rows:
        for name,can_use,can_drop in r['belt']:assert not can_use and can_drop==(name!='Potion Slot')
        if r['screen']=='GRID':assert 'cancel' not in r['rights'] and not r['confirm'] and r['shown']==grid['shown']
    if matrix:
        lines=out.pop('matrix');p=HERE/f'ASTRO_{i}_MATRIX.tsv.gz';m=len(grid['shown'])
        assert len(lines)==math.perm(m,3);p.write_bytes(gzip.compress(('\n'.join(lines)+'\n').encode(),mtime=0));out.update(matrix_sha256=files.sha(p),triples=len(lines))
    out.update(index=i,branch=label,physical_positions=grid['shown'],accepted=chosen,position_hash=files.sha(HERE/f'POSITION_{i}.json'))
    files.write(HERE/f'ASTRO_{i}_{label}.json',out);print(i,label,grid['shown'],chosen,[c[:2] for c in f['deck'][-3:]],flush=True)
if __name__=='__main__':
    jobs=[(int(s.split(':')[0]),s.split(':')[1]) for s in sys.argv[1:]] or PLANS
    for i,label in jobs:run(i,label)
