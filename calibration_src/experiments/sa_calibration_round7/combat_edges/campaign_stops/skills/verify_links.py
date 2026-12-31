from concurrent.futures import ProcessPoolExecutor
from .. import survey,verify_match
from . import session,verify,candidate,draw_links

def job(r):
    e,s,f,n=verify_match.replay(candidate,r)
    assert n==len(r['actions']) and f.page==session.GRID
    out=draw_links.project(e,f);v=out.state.vector
    raw,cards,grid=e._r7_skill_grid
    links=tuple(int(x) for x in v[2684:2684+len(grid)])
    assert len(set(links))==len(links)
    instances=[]
    for physical,ref in zip(grid,links):
        j=ref-11;off=1816+4*j; cid,uid,up,cost,turn,free,misc=cards[2][physical]
        assert v[1313+2*j:1315+2*j]==(cid,up) and v[off:off+4]==(cost,turn,misc,free)
        instances.append(dict(physical_id=uid,public_ref=ref,card=[cid,up,cost,turn,misc,free]))
    return dict(seed=r['seed'],path=n,menu=instances)

def control():
    a=(103,7,0,1,1,0,0);b=(103,8,0,1,0,1,0);v=[0]*3118;v[1313:1317]=[103,0,103,0];v=tuple(v)
    aa,ab=draw_links.values(v,(a,b),(0,1));ba,bb=draw_links.values(v,(b,a),(0,1))
    assert aa==ba and ab[1:3]==(12,11) and bb[1:3]==(11,12)
    assert draw_links.values(v,(a,tuple([a[0],42,*a[2:]])),(0,1))==draw_links.values(v,(a,tuple([a[0],42,*a[2:]])),(1,0))
    return dict(old_refs=[0,0],first=ab[1:3],swapped=bb[1:3],equal_faces=True)

if __name__=='__main__':
    samples=[r for r in verify.cases() if 'SECRET_TECHNIQUE' in next(x for x in survey.disk.read(verify.HERE/'RESULT.json')['cases'] if x['seed']==r['seed'])['page']]
    with ProcessPoolExecutor(2) as pool:results=list(pool.map(job,samples))
    assert len(results)==32
    survey.disk.write(verify.HERE/'DRAW_LINKS.json',dict(rows=results,control=control()));print(len(results),sum(len(x['menu']) for x in results))
