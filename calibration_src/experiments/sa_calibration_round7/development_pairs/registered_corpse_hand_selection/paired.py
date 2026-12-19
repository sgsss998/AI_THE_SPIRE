"""Check the true hidden combat state, menu, and physical card identity at every edit of the hand."""
import json,gzip,sys
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_death_lifecycle import paired as old
from . import capture,candidate
NATIVE=dict(old.NATIVE,POINTY='BanditChild',ROMEO='BanditLeader',BEAR='BanditBear',CENTURION='Centurion',MYSTIC='Healer')
compare=bind(old.old.compare,NATIVE=NATIVE,norm=old.norm,session=SimpleNamespace(**dict(vars(old.old.session),IDS=old.ids)))
def inputs(i):
    db=capture.survey.d;c=next(x for x in db.read(capture.survey.HERE/'SOURCE_48.json')['cases'] if x['index']==i)
    a=json.loads(gzip.decompress((capture.survey.old.NEW/c['path']).read_bytes()))['row']['actions']
    return c,a
def test(i):
    db=capture.survey.d;p=capture.HERE/f'ORIGINAL_{i}.json';native=db.read(p);c,actions=inputs(i)
    assert native['status']=='settled' and native['case']==db.sha(capture.HERE/f'CASE_{i}.json')
    e,s,f=old.replay(candidate,c['job'],actions[:-1]);lookup={};result=[]
    for j,r in enumerate(native['rows']):
        if j:
            cmd=native['rows'][j-1]['command'].split()
            a=actions[-1] if j==1 else 110+int(cmd[1]) if cmd[0] in ('choose','replace') else 179 if cmd[0]=='undo' else 172
            if not f.supported_actions[a]:
                result.append(dict(step=f.engine_steps,unavailable=a,page=f.page,gaps=f.action_gaps));break
            prev=f;f=old.step(s,f,a)
            assert not candidate.checks.audit_transition(prev,a,f)
        assert not candidate.checks.audit_frame(f)
        w=r['witness'];extra={};hand=w['hand'];screen=r['screen']
        if screen=='HAND_SELECT':
            order=e._raw.hand_order
            if not order.active:extra['order_missing']=True
            elif len(order.remaining)!=len(w['hand']) or len(order.selected)!=len(w['selected']):extra['order_counts']=(order.remaining,order.selected,len(w['hand']),len(w['selected']))
            else:
                physical=old.old.source.snapshot(e,f)['piles'][0]
                for label,slots,items in [('visible',order.remaining,w['hand']),('marked',order.selected,w['selected'])]:
                    actual=[physical[k][1] for k in slots];expected=[lookup.get(n[0]) for n in items]
                    if actual!=expected:extra[label]={'sim':actual,'original':expected}
                hand=[None]*len(physical)
                for k,n in zip((*order.remaining,*order.selected),(*w['hand'],*w['selected'])):hand[k]=n
        actors=[]
        for monster in r['actors']:
            if 'move_adjusted_damage' not in monster:
                assert monster['intent']=='NONE' and 'Runic Dome' in dict(r['held'])
                monster=dict(monster,move_adjusted_damage=-1,move_hits=0)
            actors.append(monster)
        dif,rights=compare(e,f,dict(r,actors=actors,witness=dict(w,hand=hand)),lookup,j==0)
        dif.update(extra);result.append(dict(step=f.engine_steps,command=r['command'],menu=rights,differences=dif,gaps=f.action_gaps))
    sig=candidate.interface_signature().state_sha256;folder=capture.HERE/'paired'/sig;folder.mkdir(parents=True,exist_ok=True)
    db.write(folder/f'{i}.json',dict(index=i,signature=sig,original=db.sha(p),rows=result,objects=lookup))
    print(i,[(r.get('unavailable'),list(r.get('differences',{})),r['gaps']) for r in result],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(test,map(int,sys.argv[1:])))
