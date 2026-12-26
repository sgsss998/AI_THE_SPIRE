"""Replay empirical game branches and every distinct physical card selection from the same grid."""
import gzip
import json
import os
import traceback
from ..following_combat.capture import replay,step,legal
from ..registered_wheel_removal.source import current
from ..registered_dagger_roster.integration import geometry_for
from ..registered_joint_boundaries.campaign import receipt
from ..registered_family_candidate import geometry
from ..calibrated_worker import build
from . import candidate,session
from .source import HERE,FILES

def checked_step(controller,f,a):
    g=step(controller,f,a)
    assert not candidate.checks.audit_frame(g) and not candidate.checks.audit_transition(f,a,g)
    return g

def original_branches(i,src):
    results=[]
    for path in sorted(HERE.glob(f'RETAIL_{i}_*.json')):
        evidence=FILES.read(path)
        assert evidence['input']==FILES.sha(HERE/f'SOURCE_{i}.json')
        e,s,f=replay(candidate,src['job'],src['prefix'][:-1])
        pos=evidence['position']
        steps=[(r['state'],r['command']) for r in evidence['rows']]
        skipped=pos is None
        for j,(native,command) in enumerate(steps):
            state=current(e,f)
            assert state['held']==native['held'] and list(state['stats'][:5])==native['stats']
            assert [x[:2] for x in state['master']]==[x[:2] for x in native['deck']]
            if native['screen']=='GRID':
                assert f.page==session.PAGE and legal(f)==list(range(110,110+len(native['cards'])))
                assert [c[2] for c in native['cards']]==[x[2] for x in native['deck']]
                assert not native['confirm']
            if native['screen']=='MAP':assert f.state.vector[6]==5
            if command:
                if skipped and j==1 and f.state.vector[6]==5:
                    assert native['options']==['leave'] and len(legal(f))>=1
                    continue
                a=110+int(command.split()[1])
                f=checked_step(s,f,a)
        results.append(dict(branch=path.name,original=FILES.sha(path),decisions=len(steps)-1))
    assert len(results)==3
    return results

def every_position(i,src):
    e,s,f=replay(candidate,src['job'],src['prefix'])
    assert f.page==session.PAGE and f.policy_mask==f.supported_actions and not f.action_gaps
    before=current(e,f);deck=before['master'];count=len(deck)
    assert legal(f)==list(range(110,110+count))
    assert tuple(f.state.vector[2684:2684+count])==tuple(range(203,203+count))
    rows=[]
    for index in range(count):
        rd,wr=os.pipe()
        pid=os.fork()
        if not pid:
            os.close(rd)
            try:
                g=checked_step(s,f,110+index);result=current(e,g)
                assert result['master']==deck+[[*deck[index][:3],False]] and result['held']==before['held']
                assert result['rng']==before['rng'] and result['keys']==before['keys']
                assert g.page=='PERMANENT_CARD_LEAVE' and legal(g)==[110]
                end=checked_step(s,g,110);assert end.state.vector[6]==5
                code=dict(position=index,card=deck[index][:2],original_bottled=deck[index][3],new_bottled=result['master'][-1][3])
            except BaseException:
                code=dict(error=traceback.format_exc())
            os.write(wr,json.dumps(code).encode());os.close(wr);os._exit(0)
        os.close(wr)
        with os.fdopen(rd) as stream:row=json.load(stream)
        _,status=os.waitpid(pid,0)
        assert status==0 and 'error' not in row,row
        rows.append(row)
    return rows

def run(i):
    src=FILES.read(HERE/f'SOURCE_{i}.json')
    branches=original_branches(i,src);rows=every_position(i,src)
    worker=build(geometry_for(candidate.runtime,geometry))
    _,body=worker(src['job'],candidate.__name__,2000)
    raw=json.loads(body);assert raw['determinism']['matched'] and raw['audited_process_sha256']==receipt(raw,src['job'])
    assert raw['actions'][:len(src['prefix'])]==src['prefix']
    dest=HERE/f'ROUTE_{i}.json.gz';dest.write_bytes(gzip.compress(body.encode(),mtime=0))
    report=dict(index=i,signature=candidate.interface_signature().state_sha256,source=src['route'],old_step=len(src['prefix']),
                native=branches,public_card_choices=rows,route=FILES.sha(dest),floor=raw['engine_floor'],reason=raw['reason'],
                decisions=len(raw['actions']),first_partial=raw['first_partial'],first_semantic=raw['first_semantic'])
    FILES.write(HERE/f'PAIRED_{i}.json',report)
    print(i,len(rows),raw['reason'],raw['engine_floor'],len(raw['actions']),flush=True)

if __name__=='__main__':
    import sys
    for v in sys.argv[1:]:run(int(v))
