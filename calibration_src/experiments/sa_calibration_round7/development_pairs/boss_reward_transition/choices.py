from . import repro,edition
from ... import campaign
from ...shop_range.audit import REL
from ...event_results.session import deck

def run():
    job,prefix=repro.inputs();rows=[]
    for path in ((171,), (110,177), (110,110),(110,111),(110,112)):
        e,s,f=repro.replay(edition,job,prefix)
        chest=repro.step(s,f,171);assert chest.page=='BOSS_CHEST_ROOM' and repro.legal(chest)==[110,171]
        before=tuple(e._source._env.observe());raw=tuple(before[j:j+6] for j in (322,328,334,340))
        initial=tuple(int(before[j]) for j in range(32,112,2) if before[j]);labels=[REL[int(r[1])] for r in raw[:3]]
        x=chest
        picker=None
        for n,a in enumerate(path):
            assert a in repro.legal(x)
            x=repro.step(s,x,a)
            if n==0 and a==110:
                picker=dict(page=x.page,legal=repro.legal(x))
                assert picker['legal']==[110,111,112,177]
        after=tuple(e._source._env.observe());ids=tuple(int(after[j]) for j in range(32,112,2) if after[j])
        if path==(110,177):
            assert x.page==chest.page and after==before
        elif path==(171,):assert initial==ids and after[4]==before[4]+1
        else:
            selected=int(raw[path[1]-110][1]); assert selected in ids and set(ids)-set(initial)=={selected}
        empty=None
        if x.page=='BOSS_EMPTY_CAGE_GRID':
            picks=[]
            for _ in range(2):
                a=next(a for a in repro.legal(x) if 110<=a<170 and a not in picks)
                picks.append(a)
                x=repro.step(s,x,a)
            settled=tuple(e._source._env.observe())
            assert len(deck(settled))==len(deck(before))-2
            empty=dict(picks=picks,before_size=len(deck(before)),after_size=len(deck(settled)))
        rows.append(dict(inputs=path,picker=picker,empty_cage=empty,shelf=labels,after=x.page,available=repro.legal(x),gaps=x.action_gaps,
                         keys_before=list(map(int,before[12:15])),keys_after=list(map(int,after[12:15])),relics_before=initial,relics_after=ids))
        print(path,labels,x.page,repro.legal(x),flush=True)
    campaign.write(repro.HERE/'CHOICES.json',dict(seed=job['seed'],cases=rows))
if __name__=='__main__':run()
