"""Pair all exposed wheel choices to native UUIDs; test empty-belt evidence separately from held bottles."""
import sys
from dataclasses import replace
from . import source,edition,session,original
from ..act_two_registered_grids.paired import fork_test
from ..registered_wheel_removal import paired as old
from ...background_native.offscreen_probe import RETAIL
from silent_env.action193 import choice_action
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

def opening(i):
    doc=source.campaign.read(source.HERE/f'SOURCE_{i}.json');job,actions,_=source.job_trace(i)
    return source.replay(edition,job,actions[:doc['start']['after']])

def step(s,f,a):
    prev=f;f=source.step(s,f,a);assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(prev,a,f)
    return f

def path(i,e,s,f,doc):
    p=source.HERE;io=source.campaign;seed_doc=io.read(p/f'SOURCE_{i}.json')
    assert doc['source']==RETAIL and doc['input']==io.sha(p/f'SOURCE_{i}.json')
    assert doc['peer']==io.sha(source.old.HERE/'peer.py') and doc['fixture_sources']['WheelTrace.java']==io.sha(source.old.HERE/'WheelTrace.java')
    assert doc['fixture_sources']['EventPosition.java']==io.sha(p.parent/'event_deck_selection'/'EventPosition.java')
    start=doc['rows'][0]['deck'];mapping=None;pending=None;output=[]
    assert [r['op'] for r in doc['rows'][:-1]]==doc['script']
    assert [r[0] for r in doc['denied']]==[op for op in doc['script'] if op.startswith('deny_')]
    for row in doc['rows']:
        op=row.get('op');v=f.state.vector;mask=set(source.legal(f));snap=source.old.current(e,f);aid=None
        assert list(v[:5])==row['stats'] and list(v[12:15])==row['keys'] and snap['held']==row['held']
        assert [c[:2] for c in row['deck']]==[z[:2] for z in snap['master']]
        assert len(set(c[2] for c in row['deck']))==len(row['deck']) and all(z==['Potion Slot',False,False] for z in row['belt'])
        assert not any(snap['belt']) and len(snap['belt'])==len(row['belt'])
        assert list(snap['rng'])==row['rng'] and not f.action_gaps and f.policy_mask==f.supported_actions,(i,op,f.page)
        if op in ('play','spin','prize','leave'):
            assert row['ui']=='EVENT' and mask=={110} and len(row['options'])==1
            if op!='leave':
                assert f.page=='WHEEL_REMOVE_'+op.upper()
                if op=='prize':assert row['wheel']==4 and v[2970]==128
            else:
                assert f.page==session.old.physical.grid.PREFIX+'LEAVE' and row['deck']==[c for j,c in enumerate(start) if j!=pending]
            aid=110
        elif row['ui']=='GRID':
            assert not row['cancel'] and row['purge'] and row['deck']==start
            if not row['confirm']:
                mapping=[start.index(c) for c in row['shown']]
                assert mapping==list(range(1,len(start))) and [int(v[2684+j])-203 for j in range(len(mapping))]==mapping
                assert mask=={choice_action(j) for j in range(len(mapping))} and 'cancel' not in row['rights']
                if op.startswith('physical'):
                    pending=int(op[8:]);aid=choice_action(mapping.index(pending))
                else:
                    assert op in ('deny_cancel','deny_past_end')
            else:
                assert f.page==session.old.physical.grid.PREFIX+'PREVIEW' and mask=={172,173} and {'confirm','cancel'}<=set(row['rights'])
                assert row['preview_uuid']==start[pending][2] and [j for j in range(len(mapping)) if v[325+6*j]]==[mapping.index(pending)]
                aid={'confirm':172,'undo':173}[op]
        else:
            assert row['ui']=='MAP' and v[6]==5 and row['deck']==[c for j,c in enumerate(start) if j!=pending]
        output.append(dict(op=op,screen=f.page,aid=aid,uuid=row['preview_uuid'],remaining=len(row['deck']),relics=row['held']))
        if aid is not None:f=step(s,f,aid)
        if op=='undo':pending=None
    return output

def all_positions(e,s,f,j):
    for _ in range(3):f=step(s,f,110)
    initial=f.state.vector;cards=session.old.physical.current_deck(e)
    idx=int(initial[2684+j])-203;f=step(s,f,choice_action(j));f=step(s,f,173)
    assert f.state.vector==initial and session.old.physical.current_deck(e)==cards
    f=step(s,f,choice_action(j));f=step(s,f,172)
    assert source.legal(f)==[110] and session.old.physical.current_deck(e)==cards[:idx]+cards[idx+1:]
    f=step(s,f,110);assert f.state.vector[6]==5
    return dict(position=idx,face=e._source._backend.CARD_IDS[cards[idx][0]-1],remaining=len(cards)-1,held=source.old.current(e,f)['held'])

def negative(i,e,s,f):
    out=[]
    for name,a in [('no prize choice yet',111),('no bottle to drink',70),('no bottle to discard',105)]:
        try:s.step(a,frame_id=f.frame_id,action_version=f.action_version)
        except UnverifiedSemanticsError:out.append(name)
        else:raise AssertionError(name)
    before=f;f=step(s,f,110)
    try:s.step(110,frame_id=before.frame_id,action_version=f.action_version)
    except StaleFrameError:out.append('expired play')
    else:raise AssertionError('old play')
    f=step(s,f,110);f=step(s,f,110)
    for name,a in [('no initial undo',173),('no early confirmation',172),('no grid skip',171),('no last-plus-one slot',choice_action(len(source.legal(f))))]:
        assert a not in source.legal(f)
        try:s.step(a,frame_id=f.frame_id,action_version=f.action_version)
        except UnverifiedSemanticsError:out.append(name)
        else:raise AssertionError(name)
    return out

def run(i):
    e,s,f=opening(i);p=source.HERE;io=source.campaign
    assert f.page=='WHEEL_REMOVE_PLAY'
    native={n:fork_test(path,i,e,s,f,io.read(p/f'RETAIL_{n}.json')) for n,(index,_) in original.SCRIPTS.items() if index==i}
    rows=[fork_test(all_positions,e,s,f,j) for j in range(len(session.old.physical.current_deck(e))-1)]
    neg=fork_test(negative,i,e,s,f)
    io.write(p/f'PAIRED_{i}.json',dict(signature=edition.interface_signature().state_sha256,native=native,positions=rows,negative=neg))
    print(i,len(rows),[len(v) for v in native.values()],len(neg),flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if len(sys.argv)>1 else (3064,2166):run(i)
