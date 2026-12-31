"""Match original card UUIDs, the full potion menu and the actual leave-to-map transition."""
from . import source,edition,original
from ..following_combat.capture import replay,step,legal
from ..registered_wheel_removal.source import current
from ..act_two_registered_grids.paired import fork_test
from ... import campaign

def branch(e,s,f,name):
    path=source.HERE/f'ORIGINAL_{name}.json'
    rows=campaign.read(path)['rows'];master=rows[0]['deck'];by_uuid={c[2]:i for i,c in enumerate(master)}
    first_grid=next(r for r in rows if r['ui']=='GRID')
    positions=[by_uuid[c[2]] for c in first_grid['shown']]
    selected=None;checked=[]
    for r in rows:
        op=r.get('op');live=current(e,f);mask=set(legal(f));ui=r['ui']
        assert list(live['stats'][:5])==r['stats'] and list(live['keys'])==r['keys']
        assert list(live['rng'])==r['rng']
        assert live['held']==r['held'] and [c[:2] for c in live['master']]==[c[:2] for c in r['deck']]
        slots=[None if q[0]=='Potion Slot' else q[0] for q in r['belt']]
        assert live['belt']==slots
        drug={105} if slots[0] else set()
        if ui=='GRID':
            assert positions==[by_uuid[c[2]] for c in r['shown']]
            assert list(f.state.vector[2684:2684+len(positions)])==[203+i for i in positions]
            if r['confirm']:
                assert selected is not None and by_uuid[r['preview_uuid']]==selected
                assert mask==drug|{172,173} and f.state.vector[325+6*positions.index(selected)]==1
            else:
                assert mask==drug|set(range(110,143))
        elif ui=='EVENT':assert mask==drug|({110,111} if op=='upgrade' else {110})
        else:assert ui=='MAP' and op is None and f.state.vector[6]==5
        a=None
        if op in ('upgrade','leave'):a=110
        elif op and op.startswith('physical'):
            selected=int(op[8:]);a=110+positions.index(selected)
        elif op=='undo':a=173;selected=None
        elif op=='drop0':a=105
        elif op=='confirm':a=172
        elif op and op.startswith('deny_'):
            forbidden={'deny_use':70,'deny_confirm':172,'deny_past_end':143}[op]
            assert forbidden not in mask
        checked.append(dict(screen=ui,operation=op,model_action=a,belt=slots))
        if a is not None:
            before=f;f=step(s,f,a)
            assert not edition.checks.audit_transition(before,a,f) and not edition.checks.audit_frame(f)
    return dict(rows=checked,original=campaign.sha(path))

def commit_slot(e,s,f,slot,positions):
    f=step(s,f,110);f=step(s,f,110+slot);f=step(s,f,173)
    f=step(s,f,110+slot);pre=current(e,f);f=step(s,f,172);post=current(e,f)
    pos=positions[slot]
    assert all((a[0],a[1]+int(i==pos),*a[2:])==tuple(b) for i,(a,b) in enumerate(zip(pre['master'],post['master'],strict=True)))
    assert pre['rng']==post['rng'] and pre['held']==post['held'] and pre['stats']==post['stats']
    f=step(s,f,110);assert f.state.vector[6]==5
    return pos

def run():
    job,actions=source.inputs();e,s,f=replay(edition,job,actions[:-1])
    native=campaign.read(source.HERE/'ORIGINAL_retain.json')['rows']
    identities={c[2]:i for i,c in enumerate(native[0]['deck'])}
    original_positions=[identities[c[2]] for c in native[1]['shown']]
    groups={k:fork_test(branch,e,s,f,k) for k in original.SCRIPTS}
    commits=[fork_test(commit_slot,e,s,f,i,original_positions) for i in range(len(original_positions))]
    assert commits==original_positions and len(commits)==33
    out=dict(signature=edition.interface_signature().state_sha256,groups=groups,confirmed_physical_positions=commits)
    campaign.write(source.HERE/'PAIRED.json',out)
    print(len(commits),sum(len(g['rows']) for g in groups.values()),flush=True)
if __name__=='__main__':run()
