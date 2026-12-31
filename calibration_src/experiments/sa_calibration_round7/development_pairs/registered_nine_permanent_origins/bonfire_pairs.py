"""Compare each retail state to the public Gym, then check every presented physical occurrence in isolation."""
from . import source,bonfire_edition as edition
from ..registered_wheel_removal.source import current
from ..act_two_registered_grids.paired import fork_test
from ..following_combat.capture import replay,legal,step
from ...opening_edges.shrine.session import TIERS
def commit_slot(e,s,f,j,positions):
    f=step(s,f,110);f=step(s,f,110);f=step(s,f,110+j);f=step(s,f,173);f=step(s,f,110+j)
    before=current(e,f);f=step(s,f,172);after=current(e,f);pos=positions[j]
    assert after['master']==before['master'][:pos]+before['master'][pos+1:]
    tier=TIERS[before['master'][pos][0]];hp,maximum=before['stats'][:2]
    maximum+=10*(tier=='rare')
    hp=maximum if tier in ('rare','uncommon') else min(maximum,hp+5) if tier in ('common','special') else hp
    assert tuple(after['stats'][:2])==(hp,maximum) and after['rng']==before['rng']
    assert after['held']==before['held']+([['Spirit Poop',-1]] if tier=='curse' else [])
    f=step(s,f,110);assert f.state.vector[6]==5
    return pos
def branches(i):
    c=source.files.read(source.HERE/f'CASE_{i}.json');job=c['job'];p=job['process_rng'];data={}
    for label in (('common','uncommon') if i==6199 else ('curse','rare')):
        ref=source.HERE/f'BONFIRE_{i}_{label}.json';retail=source.files.read(ref);positions=retail['physical_positions']
        gym=edition.SilentA20(process_master='registered-bonfire');gym.reset(seed=job['seed'],options={'process_words':p['initial_words'],'shop_pitch':p['shop_pitch']})
        def apply(a):
            b=gym.frame;assert gym.action_masks()[a];obs,_,terminal,trunc,inf=gym.step(a);f=gym.frame
            assert not terminal and not trunc and tuple(obs)==f.state.vector and not edition.checks.audit_frame(f) and not edition.checks.audit_transition(b,a,f)
        for a in c['prefix']:apply(a)
        uuids={v[2]:j for j,v in enumerate(retail['rows'][0]['deck'])};selected=None;checks=[]
        for row in retail['rows']:
            op=row.get('op');f=gym.frame;v=f.state.vector;cur=current(gym.engine,f);actions=set(legal(f));belt=[None if x[0]=='Potion Slot' else x[0] for x in row['belt']]
            assert list(cur['stats'][:5])==row['stats'] and list(cur['keys'])==row['keys'] and list(cur['rng'])==row['rng']
            assert cur['held']==row['held'] and cur['belt']==belt and [x[:2] for x in cur['master']]==[x[:2] for x in row['deck']]
            assert tuple(gym.action_masks())==f.supported_actions
            a=None;drop={105+j for j,x in enumerate(row['belt']) if x[2]}
            if row['ui']=='GRID':
                assert positions==[uuids[c[2]] for c in row['shown']] and list(v[2684:2684+len(positions)])==[203+j for j in positions]
                if row['confirm']:
                    assert selected==uuids[row['preview_uuid']] and v[325+6*positions.index(selected)]==1
                    assert actions==drop|{172,173}
                else:assert actions==drop|set(range(110,110+len(positions)))
            elif row['ui']=='EVENT':assert actions==drop|set(range(110,110+len(row['options'])))
            else:assert row['ui']=='MAP' and op is None and v[6]==5
            if op in ('intro','offer','leave'):a=110
            elif op=='undo':a=173;selected=None
            elif op=='confirm':a=172
            elif op and op.startswith('drop'):a=105+int(op[-1])
            elif op and op.startswith('physical'):selected=int(op[8:]);a=110+positions.index(selected)
            elif op and op.startswith('deny'):
                absent={'deny_cancel':173,'deny_use0':70,'deny_use1':71,'deny_past_end':110+len(positions)}[op];assert absent not in actions
            checks.append([row['ui'],op,a,sorted(actions)])
            if a is not None:apply(a)
        gym.close();data[label]=dict(original=source.files.sha(ref),rows=checks)
    e,s,f=replay(edition,job,c['prefix']);rows=[fork_test(commit_slot,e,s,f,j,positions) for j in range(len(positions))];assert rows==positions
    out=dict(index=i,sig=edition.interface_signature().state_sha256,case=source.files.sha(source.HERE/f'CASE_{i}.json'),groups=data,every_occurrence=rows)
    source.files.write(source.HERE/f'BONFIRE_PAIRED_{i}.json',out);print(i,len(rows),flush=True)
if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else (6199,9627):branches(i)
