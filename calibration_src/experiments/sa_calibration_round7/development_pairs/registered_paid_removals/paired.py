"""Pair original UUIDs, all purse/health effects, held bottle and confirmed deck order."""
import sys
from silent_env.action193 import choice_action
from . import source,edition,original,session
from ..act_two_registered_grids.paired import fork_test
from ...background_native.offscreen_probe import RETAIL

def apply(s,f,a):
    assert a in source.legal(f),(f.page,a,source.legal(f))
    old=f;f=source.step(s,f,a)
    assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(old,a,f)
    return f

def branch(e,s,f,name,src):
    p=source.HERE;io=source.campaign;file=p/f'RETAIL_{name}.json';doc=io.read(file)
    assert doc['source']==RETAIL and doc['status']=='settled' and doc['input']==io.sha(p/f"SOURCE_{src['job']['index']}.json")
    assert doc['peer']==io.sha(p/'peer.py') and doc['fixture_sources']['PaidTrace.java']==io.sha(p/'PaidTrace.java')
    assert doc['fixture_sources']['EventPosition.java']==io.sha(p.parent/'event_deck_selection'/'EventPosition.java')
    assert doc['script']==[r['op'] for r in doc['rows'][:-1]] and doc['denied']==[x for x in doc['denied'] if x[1]]
    assert [x[0] for x in doc['denied']]==[a for a in doc['script'] if a.startswith('deny_')]
    first=doc['rows'][0];deck=first['deck'];expected_deck=list(deck);pending=None;positions=None;paired=[]
    for row in doc['rows']:
        mask=set(source.legal(f));v=f.state.vector;model=source.current(e,f);op=row.get('op');rights=row['rights']
        assert [x[:2] for x in model['master']]==[x[:2] for x in row['deck']] and expected_deck==row['deck']
        assert list(v[:5])==row['stats'] and list(v[12:15])==row['keys'] and model['held']==row['held'],(name,op,row['held'],model['held'])
        assert list(model['rng'])==row['rng']
        assert [x or 'Potion Slot' for x in model['belt']]==[x[0] for x in row['belt']]
        belt={105+i for i,(_,_,drop) in enumerate(row['belt']) if drop}|{70+i for i,(_,use,_) in enumerate(row['belt']) if use}
        assert mask.intersection(range(70,110))==belt,(op,mask,belt)
        compressed=f.state.vector[6]==5 and op=='leave' and row['ui']=='EVENT'
        aid=None
        if row['ui']=='EVENT':
            if compressed:
                assert row['options']==['leave'] and name in ('cleric_heal','beggar_leave')
            else:
                assert mask==set(range(110,110+len(row['options'])))|belt and 'choose' in rights,(op,sorted(mask),row['options'])
                aid=110+int(row['cmd'].split()[1])
                if op=='pay':
                    assert aid==src['action'] and v[2970+9*(aid-110):2979+9*(aid-110)]==(130,0,75,0,0,0,0,0,1)
                if op=='continue':assert f.page=='PAID_BEGGAR_CONTINUE' and row['stats'][2]==first['stats'][2]-75
        elif row['ui']=='GRID':
            assert row['purge'] and not row['cancel'] and row['stats'][2]==first['stats'][2]-75
            assert not f.action_gaps and f.policy_mask==f.supported_actions
            if row['confirm']:
                assert set(rights)>={'confirm','cancel'} and pending is not None
                assert row['preview_uuid']==deck[pending][2] and mask=={172,173}|belt
                assert [j for j in range(len(positions)) if v[325+6*j]]==[positions.index(pending)]
                if op=='confirm':aid=172;del expected_deck[pending]
                if op=='undo':aid=173;pending=None
            else:
                assert 'confirm' not in rights and 'cancel' not in rights
                positions=[deck.index(card) for card in row['shown']]
                assert positions==list(range(1,len(deck))) and len({card[2] for card in row['shown']})==len(positions)
                assert [int(v[2684+j])-203 for j in range(len(positions))]==positions
                assert mask=={choice_action(j) for j in range(len(positions))}|belt
                if op.startswith('physical'):
                    pending=int(op[8:]);assert int(row['cmd'].split()[1])==positions.index(pending);aid=choice_action(positions.index(pending))
            if op=='drop0':aid=105
            if op.startswith('deny_'):
                denied={'deny_use':70,'deny_cancel':173,'deny_confirm':172,'deny_past_end':choice_action(len(positions))}[op]
                assert denied not in mask
        else:
            assert row['ui']=='MAP' and v[6]==5 and op is None
        paired.append(dict(op=op,action=aid,screen=f.page,legal=sorted(mask),selected_uuid=row['preview_uuid'],stats=row['stats'],compressed=compressed))
        if aid is not None:f=apply(s,f,aid)
    return dict(source=io.sha(file),rows=paired,remaining=[c[2] for c in expected_deck])

def exhaustive(e,s,f,i,n):
    f=apply(s,f,source.case(i)['actions'][-1])
    if i!=3064:f=apply(s,f,110)
    before=session.physical.current_deck(e);index=int(f.state.vector[2684+n])-203
    a=choice_action(n);initial=f.state.vector
    f=apply(s,f,a);f=apply(s,f,173);assert f.state.vector==initial
    f=apply(s,f,a);f=apply(s,f,172)
    if i==3064:f=apply(s,f,110)
    assert f.state.vector[6]==5 and session.physical.current_deck(e)==before[:index]+before[index+1:]
    return dict(row=n,position=index,face=e._source._backend.CARD_IDS[before[index][0]-1],hp=f.state.vector[0],max_hp=f.state.vector[1],gold=f.state.vector[2])

def run(i):
    e,s,f=source.opening(i,edition);p=source.HERE;io=source.campaign;src=io.read(p/f'SOURCE_{i}.json')
    samples={name:fork_test(branch,e,s,f,name,src) for name,(idx,_) in original.SCRIPTS.items() if i==idx}
    slots=[fork_test(exhaustive,e,s,f,i,j) for j in range(len(src['before']['master'])-1)]
    io.write(p/f'PAIRED_{i}.json',dict(signature=edition.interface_signature().state_sha256,groups=samples,slots=slots))
    print(i,{k:len(x['rows']) for k,x in samples.items()},len(slots),flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if len(sys.argv)>1 else source.CASES:run(i)
