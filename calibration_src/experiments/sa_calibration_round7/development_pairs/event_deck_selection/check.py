from .survey import HERE,CASES,IDS,campaign,replay,step
from . import edition,session
from experiments.sa_calibration_round7.wall.verify import legal
def one(i):
    entry=campaign.read(CASES/f'{i}.json')
    e,s,before=replay(edition,entry['job'],entry['actions'][:-1])
    data=dict(index=i,option=entry['actions'][-1],origin=session.origin(e,e._current,entry['actions'][-1]),before=before.state.vector[:6])
    f=step(s,before,entry['actions'][-1]);data.update(page=f.page,mask=legal(f),gaps=f.action_gaps)
    if f.page=='WING_PRAYER_CONTINUE':
        f=step(s,f,110);data.update(grid=f.page)
    if 'GRID' in f.page and any(110<=a<170 for a in legal(f)):
        a=next(a for a in legal(f) if 110<=a<170)
        preview=step(s,f,a)
        cancel=step(s,preview,173)
        preview=step(s,cancel,a)
        result=step(s,preview,172)
        leave=step(s,result,110)
        data.update(screens=[(x.page,x.action_gaps) for x in (preview,cancel,result,leave)],end=leave.state.vector[:6])
    print(data,flush=True)
if __name__=='__main__':
    import sys
    for i in (map(int,sys.argv[1:]) if len(sys.argv)>1 else IDS):one(i)
