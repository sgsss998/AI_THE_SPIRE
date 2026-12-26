"""Check every slot by its native UUID and compare alternate acquired copies through the public Gym."""
from . import source,duplicate_edition as edition
from ..following_combat.capture import legal,replay,step
from ..registered_wheel_removal.source import current
from ..act_two_registered_grids.paired import fork_test
def copy(e,s,f,index):
    start=current(e,f);got=step(s,f,110+index);end=current(e,got)
    from .duplicate import cards
    cid=e._source._backend.CARD_IDS.index(start['master'][index][0]);curse=cards.CARD_TYPES.get(str(cid))=='CURSE'
    held=[[k,v+int(k=='Du-Vu Doll' and curse)] for k,v in start['held']]
    assert end['master']==start['master']+[start['master'][index]] and end['rng']==start['rng'] and end['stats']==start['stats'] and end['held']==held
    assert got.page=='PERMANENT_CARD_LEAVE' and not got.action_gaps and step(s,got,110).state.vector[6]==5
    return index
def run(i=2687):
    if i==2687:
        from . import duplicate_edition as edition
        c=source.files.read(source.HERE/'CASE_2687.json');choices=(11,13,0,None);form='DUPLICATE_{}.json'
    else:
        from . import combined as edition
        c=source.files.read(source.HERE/'LATER_DUPLICATOR_9734.json');choices=(0,1,2);form='DUPLICATE_9734_{}.json'
    job=c['job'];proc=job['process_rng'];branches={}
    for pos in choices:
        p=source.HERE/form.format(pos);q=source.files.read(p);rows=q['rows']
        gym=edition.SilentA20(process_master='physical-duplicates');gym.reset(seed=job['seed'],options={'process_words':proc['initial_words'],'shop_pitch':proc['shop_pitch']})
        def apply(a):
            b=gym.frame;assert gym.action_masks()[a];o,_,t,tr,_=gym.step(a);f=gym.frame
            assert not t and not tr and tuple(o)==f.state.vector and not edition.checks.audit_frame(f) and not edition.checks.audit_transition(b,a,f)
        for a in c['prefix'][:-1]:apply(a)
        snapshots=[]
        for x in rows:
            row=x['state'];cmd=x['command'];f=gym.frame;now=current(gym.engine,f);a=None;rights=set(legal(f))
            assert list(now['stats'][:5])==row['stats'] and now['held']==row['held'] and [x[:2] for x in now['master']]==[x[:2] for x in row['deck']], (pos, row['screen'], f.page, list(now['stats'][:5]),row['stats'],now['held'],row['held'],[x[:2] for x in now['master']][-2:], [x[:2] for x in row['deck']][-2:])
            assert all(not p[1] and not p[2] for p in row['belt']) and not any(now['belt'])
            if row['screen']=='GRID':
                assert row['cards']==rows[0]['state']['deck'] and not row['confirm'] and set(range(110,110+len(row['cards'])))==rights
                assert not set(('cancel','confirm')).intersection(row['commands']) and (172 not in rights and 173 not in rights)
                assert list(f.state.vector[2684:2684+len(row['cards'])])==list(range(203,203+len(row['cards'])))
            elif row['screen']=='EVENT':assert rights==set(range(110,110+len(row['options'])))
            else:assert row['screen']=='MAP' and cmd is None and f.state.vector[6]==5
            if cmd:a=110+int(cmd.split()[1]);apply(a)
            snapshots.append([row['screen'],a,sorted(rights)])
        branches[str(pos)]=dict(native=source.files.sha(p),states=snapshots);gym.close()
    e,s,f=replay(edition,job,c['prefix']);n=int(f.state.vector[22]);slots=[fork_test(copy,e,s,f,index) for index in range(n)];assert n==len(source.files.read(source.HERE/form.format(choices[0]))['rows'][0]['state']['deck'])
    source.files.write(source.HERE/('DUPLICATE_PAIRED.json' if i==2687 else 'LATER_DUPLICATE_PAIRED.json'),dict(signature=edition.interface_signature().state_sha256,branches=branches,physical=slots));print(n,flush=True)
if __name__=='__main__':
    import sys
    run(int(sys.argv[1]) if sys.argv[1:] else 2687)
