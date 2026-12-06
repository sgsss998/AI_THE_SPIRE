from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_child_split_lifecycle import paired as old
from . import source,candidate

def run(i):
    drop=i<0;i=abs(i);p,case=source.record(i);db=source.roster.d
    spec=f'{i}_105_110_172' if drop else f'{i}_110_172'
    def resolve(path):
        if drop and path.name==f'ORIGINAL_{spec}.json':return path.with_name(f'ORIGINAL_{i}_discard_110_172.json')
        return path
    def read(path):
        if path.name=='SOURCE_52.json':return dict(cases=[dict(index=i)])
        return db.read(resolve(path))
    io=SimpleNamespace(read=read,write=db.write,sha=lambda p:db.sha(resolve(p)))
    depart=SimpleNamespace(HERE=source.HERE,survey=SimpleNamespace(HERE=source.HERE,campaign=io),
        replay=old.source.replay,step=old.source.step,session=old.source.session,capture=SimpleNamespace(recover=lambda _:case['inputs']))
    def compare(engine,f,row):
        issues=old.old.compare(engine,f,row)
        state=old.old.source.snapshot(engine,f);v=f.state.vector
        belt=[old.old.cards.paired.source.POTIONS.get(k,'Potion Slot') if k else 'Potion Slot' for k in v[17:17+int(v[16])]]
        if row['belt']!=belt:issues['belt']=dict(model=belt,original=row['belt'])
        for key,group in zip(('hand','discard','draw','exhaust'),[*state['piles'][:3],state['exhaust']],strict=True):
            if key=='hand' and row['screen']=='HAND_SELECT':
                selected=engine._raw.hand_order.selected;group=[x for j,x in enumerate(group) if j not in selected]
            actual=[x[3] for x in row[key]];physical=[x[4] for x in group]
            if actual!=physical:issues[key+'_display_cost']=dict(model=physical,original=actual)
        return issues
    compare_owner=SimpleNamespace(source=old.old.source,compare=compare)
    return bind(old.test,source=depart,candidate=candidate,old=compare_owner)(spec)

if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]):run(i)
