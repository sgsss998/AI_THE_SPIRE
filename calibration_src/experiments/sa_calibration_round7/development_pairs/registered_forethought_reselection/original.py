"""Exercise replacement, selected-card clicks, the cancel key, confirmation and an out-of-range key on the archived hand."""
import gzip,json,sys
from .source import HERE,files
from ..event_deck_selection import live
CASES={'cycle':['play','rank0','rank4','rank1','rank0','rank2','rank3','confirm'],
       'undo':['play','rank0','undo','rank1','confirm'],
       'mouse':['play','rank0','mouse','rank4','confirm'],
       'mouse_strike':['play','rank0','rank4','mouse','rank1','confirm'],
       'early':['play','early','rank0','confirm'],
       'past':['play','rank0','rank5','confirm'],
       'strike1':['play','rank0','rank1','confirm'],
       'strike2':['play','rank0','rank4','confirm']}
def run(name):
    case=files.read(HERE/'CASE.json');g=case['rows'][0]['before']['raw']['game_state'];seed=g['seed'];ops=CASES[name]
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(seed=seed,game=g,ops=ops,display=display)))
        return ['-Dr7.foret='+str(root)]
    out=live.run(seed,'forethought-22-'+name,[HERE/'ForethoughtRoom.java'],HERE/'peer.py',setup)
    out.pop('last',None)
    rows=out['rows']
    if name=='undo' and rows[-2].get('interrupted_by'):
        assert rows[-2]['op']=='undo' and rows[-1]['ui']==rows[-2]['interrupted_by']
        out.update(source=files.sha(HERE/'CASE.json'),branch=name,side_effect=rows[-1]['ui'])
        (HERE/f'RETAIL_{name}.json.gz').write_bytes(gzip.compress(json.dumps(out).encode(),mtime=0))
        print(name,'keyboard opens',rows[-1]['ui'],flush=True);return
    first=rows[0]['witness'];end=rows[-1]['witness'];old=g['combat_state']
    for k,key in [('hand','hand'),('draw','draw_pile'),('discard','discard_pile'),('exhaust','exhaust_pile')]:
        assert [c[0] for c in first[k]]==[c['uuid'] for c in old[key]]
    assert rows[1]['ui']=='HAND_SELECT' and len(rows[1]['witness']['hand'])==6 and rows[1]['witness']['selected']==[]
    assert [r['op'] for r in rows[:-1]]==ops and rows[-1]['ui']=='NONE'
    selected=rows[-2]['witness']['selected'][0];assert end['draw'][0][:4]==selected[:4] and end['draw'][0][4]==bool(selected[4] or selected[3]>0)
    assert end['draw'][1:]==first['draw'] and end['hand']==rows[-2]['witness']['hand'] and end['exhaust']==first['exhaust']
    out.update(source=files.sha(HERE/'CASE.json'),branch=name,subset='Archived hand UUIDs, named piles, three sentries and player resources; previous hidden draw order is checked only within this controlled branch.')
    (HERE/f'RETAIL_{name}.json.gz').write_bytes(gzip.compress(json.dumps(out).encode(),mtime=0))
    print(name,[(r['op'],r['changed'],[a[0][:6] for a in r['witness']['selected']]) for r in rows[:-1]],end['draw'][0][:2],flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or CASES:run(n)
