from . import source,edition,session,original
from ..act_two_registered_grids.paired import fork_test
from ...background_native.offscreen_probe import RETAIL
from silent_env.action193 import choice_action
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from dataclasses import replace

def step(s,f,a):
    assert a in source.legal(f),(f.page,a,source.legal(f))
    old=f;f=source.step(s,f,a)
    assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(old,a,f)
    return f

def opening():
    e,s,f=source.opening(edition);f=step(s,f,source.source()['actions'][-1])
    assert f.page==session.old.shrine.INTRO
    return e,s,f

def path(e,s,f,name):
    p=source.HERE;io=source.campaign;file=p/f'RETAIL_{name}.json';r=io.read(file);init=r['rows'][0]['deck'];selected=None;result=[]
    assert r['source']==RETAIL and r['status']=='settled' and r['input']==io.sha(p/'CASE.json')
    assert r['peer']==io.sha(p/'peer.py') and r['fixture_sources']['BonfireTrace.java']==io.sha(p/'BonfireTrace.java')
    assert r['fixture_sources']['EventPosition.java']==io.sha(p.parent/'event_deck_selection'/'EventPosition.java')
    assert r['script']==[q['op'] for q in r['rows'][:-1]] and [q[0] for q in r['denied']]==[x for x in r['script'] if x.startswith('deny_')]
    for row in r['rows']:
        op=row.get('op');ui=row['ui'];v=f.state.vector;legal=set(source.legal(f));snapshot=source.current(e,f);a=None
        assert list(v[:5])==row['stats'] and list(v[12:15])==row['keys'] and snapshot['held']==row['held']
        assert list(snapshot['rng'])==row['rng'] and [c[:2] for c in snapshot['master']]==[c[:2] for c in row['deck']]
        assert not any(snapshot['belt']) and row['belt']==[['Potion Slot',False,False]]*2
        assert f.policy_mask==f.supported_actions and not f.action_gaps
        if ui=='EVENT':
            assert len(row['options'])==1 and 'choose' in row['rights'] and legal=={110}
            assert f.page=={'intro':session.old.shrine.INTRO,'offer':session.old.shrine.ACCEPT,'leave':'PERMANENT_CARD_LEAVE'}[op]
            if op=='leave':assert row['deck']==init[:selected]+init[selected+1:]
            else:assert row['deck']==init
            a=110
        elif ui=='GRID':
            assert row['purge'] and not row['cancel'] and row['deck']==init
            if row['confirm']:
                assert legal=={172,173} and {'confirm','cancel'}<=set(row['rights'])
                assert row['preview_uuid']==init[selected][2] and [j for j in range(23) if v[325+6*j]]==[selected-1]
                a={'undo':173,'confirm':172}[op]
            else:
                assert row['shown']==init[1:] and len({x[2] for x in row['shown']})==23
                assert [int(v[2684+j])-203 for j in range(23)]==list(range(1,24))
                assert 'cancel' not in row['rights'] and 'confirm' not in row['rights'] and legal=={choice_action(j) for j in range(23)}
                if op.startswith('physical'):
                    selected=int(op[8:]);a=choice_action(selected-1);assert row['cmd']=='choose '+str(selected-1)
                else:assert op in ('deny_cancel','deny_past_end')
        else:
            assert ui=='MAP' and v[6]==5 and row['deck']==init[:selected]+init[selected+1:]
        result.append(dict(command=op,aid=a,ui=f.page,stats=row['stats'],uuid=row['preview_uuid']))
        if a is not None:f=step(s,f,a)
        if op=='undo':selected=None
    return dict(native=io.sha(file),paired=result)

def all_positions(e,s,f,j):
    f=step(s,step(s,f,110),110);before=session.old.current_deck(e);initial=f.state.vector;position=j+1
    tier_file=source.campaign.read(source.HERE/'RARITIES.json');face=e._source._backend.CARD_IDS[before[position][0]-1]
    tier=tier_file['cards'][face]['tier'];assert session.TIERS[face]==tier
    f=step(s,f,choice_action(j));f=step(s,f,173);assert f.state.vector==initial and session.old.current_deck(e)==before
    f=step(s,f,choice_action(j));f=step(s,f,172)
    after={'basic':(15,33),'common':(20,33),'special':(20,33),'uncommon':(33,33),'rare':(43,43)}[tier]
    assert f.page=='PERMANENT_CARD_LEAVE' and f.state.vector[:3]==(*after,6)
    assert session.old.current_deck(e)==before[:position]+before[position+1:]
    f=step(s,f,110);assert f.state.vector[6]==5 and f.state.vector[:3]==(*after,6)
    return dict(slot=j,position=position,face=face,tier=tier,hp=after[0],max_hp=after[1])

def negatives(e,s,f):
    checked=[];entry=f;f=step(s,step(s,f,110),110);raw=e._raw;cards=session.old.current_deck(e);p=e._r7_picker;slots=p.positions
    assert session.positions(e,p.base,raw,cards,8)==slots and 0 not in slots
    for name,k,val in [('wrong act',4,1),('other belt width',16,3),('occupied belt',17,28),('different held relic',32,901),('not sacrifice task',26,4)]:
        vals=list(p.base.state.vector);vals[k]=val;bad=replace(p.base,state=replace(p.base.state,vector=tuple(vals)))
        assert not session.positions(e,bad,raw,cards,8);checked.append(name)
    swapped=list(cards);swapped[1],swapped[13]=swapped[13],swapped[1];assert not session.positions(e,p.base,raw,tuple(swapped),8);checked.append('mismatched physical deck')
    assert not session.positions(e,p.base,raw,tuple(cards[:-3]),8);checked.append('missing copies of Apparition')
    for label,aid in [('no grid skip',171),('no early confirmation',172),('no initial undo',173),('out of range',choice_action(23))]:
        try:s.step(aid,frame_id=f.frame_id,action_version=f.action_version)
        except UnverifiedSemanticsError:checked.append(label)
        else:raise AssertionError(label)
    preview=step(s,f,choice_action(21))
    for label,aid,fid,ver,error in [('expired grid',110,f.frame_id,f.action_version,StaleFrameError),('unrelated coordinate system',172,preview.frame_id,'wrong',InterfaceMismatch),
            ('no second candidate until undo',110,preview.frame_id,preview.action_version,UnverifiedSemanticsError)]:
        try:s.step(aid,frame_id=fid,action_version=ver)
        except error:checked.append(label)
        else:raise AssertionError(label)
    return checked

def run():
    e,s,f=opening();p=source.HERE;io=source.campaign
    rows=[fork_test(all_positions,e,s,f,j) for j in range(23)]
    rejected=fork_test(negatives,e,s,f)
    io.write(p/'POSITIONS.json',dict(signature=edition.interface_signature().state_sha256,rows=rows,rejected=rejected))
    print('positions',len(rows),'negative',len(rejected),flush=True)
def native():
    e,s,f=opening();p=source.HERE;io=source.campaign
    groups={k:fork_test(path,e,s,f,k) for k in original.SCRIPTS}
    io.write(p/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,groups=groups))
    print({k:len(v['paired']) for k,v in groups.items()},flush=True)
if __name__=='__main__':
    import sys
    (native if 'native' in sys.argv[1:] else run)()
