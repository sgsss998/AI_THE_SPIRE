"""Prove exact retail deck positions, previews, controls, RNG and committed removal."""
from . import source,session,edition,original
from ..act_two_registered_grids.paired import fork_test
from ...background_native.offscreen_probe import RETAIL
from silent_env.action193 import choice_action

def opening():
    job,actions=source.inputs();e,s,f=source.replay(edition,job,actions[:-2])
    assert f.page=='WHEEL_REMOVE_PLAY',f.page
    return e,s,f

def apply(e,s,f,a):
    assert a in source.legal(f),(a,f.page)
    old=f;f=source.step(s,f,a)
    assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(old,a,f),(old.page,a,f.page,edition.checks.audit_frame(f),edition.checks.audit_transition(old,a,f))
    return f

def path(e,s,f,doc):
    start=doc['rows'][0]['deck'];mapping=None;pending=None;out=[]
    for row in doc['rows']:
        op=row.get('op');v=f.state.vector;mask=set(source.legal(f));snap=source.current(e,f);shown=row['shown']
        assert list(v[:5])==row['stats'] and list(v[12:15])==row['keys'] and snap['held']==row['held']
        assert [x[:2] for x in snap['master']]==[c[:2] for c in row['deck']]
        assert len(row['deck'])==len({c[2] for c in row['deck']}) and [x[0] for x in row['belt']]==['Potion Slot']*len(snap['belt'])
        assert not any(p[1] or p[2] for p in row['belt']) and not any(snap['belt'])
        assert list(snap['rng'])==row['rng']
        assert not f.action_gaps and f.policy_mask==f.supported_actions
        action=None
        if op in ('play','spin','prize','leave'):
            assert mask=={110} and row['ui']=='EVENT' and 'choose' in row['rights'] and 'cancel' not in row['rights']
            if op in ('play','spin','prize'):
                assert f.page=='WHEEL_REMOVE_'+op.upper()
                if op=='prize':assert row['wheel']==4 and v[2970]==128
            else:assert f.page==session.physical.grid.PREFIX+'LEAVE' and row['deck']==[c for i,c in enumerate(start) if i!=pending]
            action=110
        elif row['ui']=='GRID':
            assert row['purge'] and not row['cancel']
            if not row['confirm']:
                actual=[start.index(c) for c in shown];mapping=actual
                assert actual==list(range(1,21))
                assert [int(v[2684+j])-203 for j in range(len(actual))]==actual
                assert [(snap['master'][i][0],snap['master'][i][1]) for i in actual]==[(c[0],c[1]) for c in shown]
                assert set(choice_action(j) for j in range(len(shown)))==mask and 171 not in mask and 172 not in mask and 173 not in mask
                assert 'confirm' not in row['rights'] and 'cancel' not in row['rights']
                if op.startswith('physical'):
                    pending=int(op[8:]);action=choice_action(actual.index(pending))
                elif not op.startswith('deny_'):raise AssertionError(op)
            else:
                assert f.page==session.physical.grid.PREFIX+'PREVIEW' and mask=={172,173}
                assert row['preview_uuid']==start[pending][2] and row['deck']==start and v[28]==1
                assert [j for j in range(len(mapping)) if v[325+6*j]]==[mapping.index(pending)]
                action={'confirm':172,'undo':173}[op]
        else:
            assert row['ui']=='MAP' and f.state.vector[6]==5 and row['deck']==[c for i,c in enumerate(start) if i!=pending]
        out.append(dict(op=op,page=f.page,action=action,selected=pending,rights=sorted(mask)))
        if action is not None:f=apply(e,s,f,action)
        if op=='undo':pending=None
    return out

def every(e,s,f,index):
    for _ in range(3):f=apply(e,s,f,110)
    before=session.physical.current_deck(e);accessible=[int(f.state.vector[2684+j])-203 for j in range(len(source.legal(f)))]
    f=apply(e,s,f,choice_action(index));assert session.physical.current_deck(e)==before
    f=apply(e,s,f,173);assert session.physical.current_deck(e)==before
    f=apply(e,s,f,choice_action(index));f=apply(e,s,f,172)
    removed=accessible[index];after=session.physical.current_deck(e)
    assert after==before[:removed]+before[removed+1:] and source.legal(f)==[110]
    f=apply(e,s,f,110);assert f.state.vector[6]==5
    return dict(menu_position=index,permanent_position=removed,face=list(before[removed][:2]),remaining=list(after))

def run():
    h=source.HERE;e,s,f=opening();paths={}
    for name in original.SCRIPTS:
        file=h/f'RETAIL_{name}.json';doc=source.campaign.read(file);assert doc['source']==RETAIL and doc['status']=='settled'
        assert doc['source_input']==source.campaign.sha(h/'SOURCE.json') and doc['peer']==source.campaign.sha(h/'peer.py')
        assert doc['fixture_sources']['WheelTrace.java']==source.campaign.sha(h/'WheelTrace.java')
        if name=='last':assert [p[0] for p in doc['denied']]==['deny_cancel','deny_confirm','deny_past_end']
        paths[name]=dict(sha=source.campaign.sha(file),steps=fork_test(path,e,s,f,doc))
    slots=[fork_test(every,e,s,f,i) for i in range(20)]
    source.campaign.write(h/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,paths=paths,slots=slots,
        frames=sum(len(x['steps']) for x in paths.values()),source=source.campaign.sha(h/'SOURCE.json')))
    print(len(paths),len(slots),flush=True)
if __name__=='__main__':run()
