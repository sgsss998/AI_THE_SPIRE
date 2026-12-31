"""Test every slot using the retail choice list, native item IDs and the final acquired physical copy."""
import json,sys
from experiments.common_relic193.pools import core_pools
from ...background_native.offscreen_probe import RETAIL
from ..bowl_doll_followups import paired as previous
from . import edition,source,session,original

def actual(f,e):
    v=f.state.vector;names=e._source._backend.CARD_IDS;actions=source.legal(f)
    views={1:'EVENT',4:'GRID',5:'MAP'}
    page=views.get(int(v[6]))
    if f.page=='PERMANENT_CARD_LEAVE':page='EVENT'
    out=dict(screen=page,stats=list(map(int,v[:4])),slots=[source.POTIONS.get(int(x),'Potion Slot') for x in v[17:17+int(v[16])]],
             deck=[[names[c-1],u] for c,u in source.deck(v)],relics=[[previous.native_relic(k),-2 if previous.native_relic(k)=='Matryoshka' and n==0 else int(n)-1] for k,n in source.relics(v)])
    if page=='MAP':return out
    assert not f.action_gaps and f.policy_mask==f.supported_actions,(page,f.action_gaps)
    mask=set(actions)
    out['belt_rights']=[[70+j in mask,105+j in mask] for j in range(len(out['slots']))]
    belt={105+j for j,p in enumerate(out['slots']) if p!='Potion Slot'}
    if page=='GRID':
        assert f.page==session.PAGE
        out['cards']=[[names[int(v[323+j*6])-1],int(v[324+j*6])] for j in range(20)]
        out['controls']=sorted(mask-belt);out['cancel']=173 in mask;out['skip']=177 in mask;out['confirm']=172 in mask
        assert not any(v[442:706]) and len(out['cards'])==len(set(c for c,n in out['cards']))==20
    else:out['controls']=sorted(mask-belt)
    return out

def original_state(r):
    page=r['screen'];out=dict(screen=page,stats=r['stats'],slots=[b[0] for b in r['belt']],relics=r['relics'],deck=[c[:2] for c in r['deck']])
    if page=='MAP':return out
    out['belt_rights']=[b[1:] for b in r['belt']]
    if page=='GRID':
        assert 'choose' in r['commands'] and not r['selected'] and not r['confirm']
        assert len(r['options'])==len(r['cards'])==20
        out.update(cards=[c[:2] for c in r['cards']],controls=list(range(110,110+len(r['cards']))),
                   cancel='cancel' in r['commands'],skip='skip' in r['commands'],confirm='confirm' in r['commands'])
    else:
        assert 'choose' in r['commands'] and len(r['options']) in (1,2)
        out['controls']=list(range(110,110+len(r['options'])))
    return out

def compare(sim,native):
    if set(sim)!=set(native):raise ValueError(('compared fields',set(sim),set(native)))
    for k,x in native.items():
        if sim[k]!=x:raise ValueError((k,sim[k],x))

def run(slot):
    path=source.HERE/f'RETAIL_{slot}.json';r=source.campaign.read(path);case=source.campaign.read(source.HERE/'SOURCE.json');plan=original.plan(slot)
    assert r['source']==RETAIL and r['seed']==case['job']['seed'] and r['plan']==plan and len(r['rows'])==len(plan)+1
    assert r['fixture_sources']['LibraryPosition.java']==source.campaign.sha(source.HERE/'LibraryPosition.java') and r['peer']==source.campaign.sha(source.HERE/'peer.py')
    assert r['case']==source.campaign.sha(source.HERE/'SOURCE.json') and r['status']=='settled'
    rejects={row['index']:row['message'] for row in r['rejected']}
    assert set(rejects)=={j for j,op in enumerate(plan) if op.startswith(('reject-','use'))}
    if slot!=-1:
        t=r['trace'];assert [c[:2] for c in t['physical']]==case['offers'] and list(map(int,t['random']))==case['end']
        assert t['cancel_hidden'] and not t['selected'] and not t['confirm_screen']
        assert len({c[2] for c in t['physical']})==20 and len({c[0] for c in t['physical']})==20
    e,s,f=source.before(edition);archive=[];picked=None
    for j,row in enumerate(r['rows']):
        op=row.get('task');m=actual(f,e);n=original_state(row)
        compressed=(slot==-1 and op=='leave' and m['screen']=='MAP' and n['screen']=='EVENT')
        if compressed:
            assert row['options']==['leave'] and n['controls']==[110] and not any(use for use,drop in n['belt_rights'])
            assert {105+i for i,(use,drop) in enumerate(n['belt_rights']) if drop}=={a for a in source.legal(f) if 70<=a<110}
            observed={k:v for k,v in n.items() if k not in ('controls','belt_rights')};observed['screen']='MAP'
        else:observed=n
        try:compare(m,observed)
        except ValueError as err:raise ValueError((slot,j,op,*err.args)) from err
        if row['screen']=='GRID':assert row['cards']==r['trace']['physical']
        aid=None
        if op is not None and j not in rejects and not compressed:
            assert op==plan[j];cmd=row['cmd'].split()
            if cmd[0]=='choose':aid=110+int(cmd[1])
            elif cmd[:2]==['potion','discard']:aid=105+int(cmd[2])
            else:raise ValueError(cmd)
            if op.startswith('pick'):picked=row['cards'][slot]
        if op is not None and j in rejects:
            cmds=row['cmd'].split()
            invalid=70+int(cmds[2]) if cmds[:2]==['potion','use'] else {'skip':177,'cancel':173,'confirm':172,'proceed':171,'choose':130}[cmds[0]]
            assert invalid not in source.legal(f)
        if j and r['rows'][j-1].get('task','').startswith('pick'):
            assert picked and row['deck'][:-1]==r['rows'][j-1]['deck']
            copy=row['deck'][-1]
            assert copy[:2]==picked[:2] and copy[2]!=picked[2] and copy[2] not in [c[2] for c in row['deck'][:-1]]
            assert row['stats'][2]==r['rows'][j-1]['stats'][2]+9
        if aid is not None:
            before=f;f=source.step(s,f,aid)
            assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(before,aid,f)
        archive.append(dict(op=op,aid=aid,rejection=rejects.get(j),compressed_rest_leave=compressed,expected=n,game=m))
    if slot==-1:
        assert not r['trace'] and r['rows'][0]['deck']==r['rows'][-1]['deck'] and r['rows'][-1]['stats']==[66,66,53,21]
    out=dict(slot=slot,original=source.campaign.sha(path),picked=picked,branch=archive,native_rejected=len(rejects),signature=edition.interface_signature().state_sha256)
    target=source.HERE/'paired';target.mkdir(exist_ok=True);source.campaign.write(target/f'{slot}.json',out)
    print(slot,len(archive),len(rejects),flush=True)
if __name__=='__main__':
    for n in map(int,sys.argv[1:]) if sys.argv[1:] else [*original.ORDER,-1]:run(n)
