"""Fork a settled single-thread public session so each physical order starts at the same full game."""
import json,os,sys,traceback
from pathlib import Path
from . import sample,candidate,session
from ...grids.verify import step

def branch(seed,limit=None):
    r=next(s for s in sample.read(sample.HERE/'INPUTS.json') if s['seed']==seed and s['module']=='wide')
    e,s,offer,grid=sample.at(r,candidate.wrap(sample.timed_offers))
    retail=sample.read(sample.HERE/'ORIGINAL.json')['results'][str(seed)];positions=retail['positions'];ids=e._source._backend.CARD_IDS
    original=session.current_deck(e);rows=[]
    for first,second,fa,r1,fb,r2 in retail['pairs'][:limit]:
        inp,out=os.pipe();pid=os.fork()
        if pid==0:
            os.close(inp)
            try:
                picked=step(s,grid,110+positions.index(first));assert picked.state.vector[325+6*positions.index(first)]==1
                assert session.current_deck(e)==original and session.reader().streams(e._source._env)[1]==tuple(r['rng'])
                confirmed=step(s,picked,110+positions.index(second))
                assert confirmed.page=='PERMANENT_CARD_LEAVE' and [k for k,b in enumerate(confirmed.supported_actions) if b]==[110]
                mapped=step(s,confirmed,110);assert mapped.state.vector[6]==5 and mapped.state.vector[:6]==offer.state.vector[:6]
                rows_now=session.current_deck(e);assert rows_now[:-2]==tuple(c for k,c in enumerate(original) if k not in (first,second))
                assert [ids[c[0]-1] for c in rows_now[-2:]]==[fa,fb] and session.reader().streams(e._source._env)[1]==tuple(r2)
                payload=dict(i=first,j=second,first=fa,second=fb)
            except BaseException:payload={'error':traceback.format_exc()}
            os.write(out,json.dumps(payload).encode());os.close(out);os._exit(0)
        os.close(out)
        with os.fdopen(inp) as f:result=json.load(f)
        _,code=os.waitpid(pid,0);assert code==0 and 'error' not in result,result
        rows.append(result)
    if limit is None:sample.write(sample.HERE/f'PUBLIC_{seed}.json',dict(seed=seed,source=sample.sha(sample.HERE/'ORIGINAL.json'),pairs=rows,scope='wide actual public engine/session from the opening, exact original RNG and survivors'))
    return len(rows)
if __name__=='__main__':print(branch(int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else None))
