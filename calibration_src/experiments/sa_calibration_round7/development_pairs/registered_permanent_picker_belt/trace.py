from . import source
import sys

def trace(i):
    c=source.files.read(source.HERE/f'CASE_{i}.json');j=c['job'];e,s,f=source.old.hand.replay(source.parent,j,[]);rows=[]
    for k,a in enumerate(c['prefix']):
        v=f.state.vector;r=e._raw;sel=r.choice_metadata.get('selection') or {};b=source.old.snapshot(e,f) if v[7] else None
        names=e._source._backend.CARD_IDS;card=None
        if b and 0<=a<60 and a%10<len(b['piles'][0]):card=names[b['piles'][0][a%10][0]-1]
        rows.append(dict(index=k,page=f.page,act=a,card=card,belt=c['inventory'] if not b else [source.old.POTIONS.get(w) for w in v[17:19]],task=sel.get('task_name'),combat=bool(v[7]),menu=source.old.hand.legal(f),piles=b and b['piles'][:2]))
        f=source.old.hand.step(s,f,a)
    source.files.write(source.HERE/f'TRACE_{i}.json',rows)
    print([(v['index'],v['page'],v['act'],v['card'],v['task'],v['belt']) for v in rows[-18:]],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):trace(i)
