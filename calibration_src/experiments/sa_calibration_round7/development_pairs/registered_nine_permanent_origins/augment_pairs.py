"""Test every ordered physical pair on the simulator against the independent retail two-card transform table."""
import gzip
from types import SimpleNamespace
from . import source,augment_edition as edition,augment
from ..following_combat.capture import legal,replay
from ..registered_wheel_removal.source import current

def run():
    i=7054;c=source.files.read(source.HERE/f'CASE_{i}.json');job=c['job'];proc=job['process_rng'];branches={}
    for mode in ('curse','duplicates','bottle','matrix'):
        path=source.HERE/f'AUGMENT_{mode}.json';q=source.files.read(path)
        gym=edition.SilentA20(process_master='two-real-drug-dealer-transforms');gym.reset(seed=job['seed'],options={'process_words':proc['initial_words'],'shop_pitch':proc['shop_pitch']})
        def apply(a):
            b=gym.frame;assert gym.action_masks()[a];o,_,t,tr,_=gym.step(a);f=gym.frame
            assert not t and not tr and tuple(o)==f.state.vector and not edition.checks.audit_frame(f) and not edition.checks.audit_transition(b,a,f)
        for a in c['prefix'][:-1]:apply(a)
        notes=[]
        for row in q['rows']:
            f=gym.frame;now=current(gym.engine,f);mask=set(legal(f));slots=q['physical'];op=row.get('input')
            assert [x[:2] for x in now['master']]==[x[1:] for x in row['deck']]
            assert now['held']==row['relics'] and list(now['stats'][:4])==[row[k] for k in ('hp','max_hp','gold','floor')]
            assert all(not p[1] and not p[2] for p in row['belt']) and not any(now['belt']);assert tuple(gym.action_masks())==f.supported_actions
            if row['screen']=='GRID':
                assert list(f.state.vector[2684:2684+len(slots)])==[203+p for p in slots] and row['shown']==slots
                assert mask==set(range(110,110+len(slots))) and row['selected']==[p for j,p in enumerate(slots) if f.state.vector[325+6*j]] and not row['confirm']
                assert 172 not in mask and 173 not in mask
            else:
                assert row['screen']=='EVENT' and mask==set(range(110,110+len(row['options'])))
            a=c['prefix'][-1] if op=='option' else 110+slots.index(q['selected'][int(op=='second')]) if op else None
            if not op:assert now['rng']==tuple(q['trace'][-1]['rng']) or list(map(str,now['rng']))==list(map(str,q['trace'][-1]['rng']))
            notes.append(dict(ui=row['screen'],chosen=row['selected'],action=a,menu=sorted(mask)))
            if a is not None:apply(a)
        apply(110);assert gym.frame.state.vector[6]==5;gym.close()
        branches[mode]=dict(original=source.files.sha(path),frames=notes)
    e,s,f=replay(edition,job,c['prefix']);q=source.files.read(source.HERE/'AUGMENT_matrix.json');table=source.HERE/'AUGMENT_MATRIX.tsv.gz';assert source.files.sha(table)==q['matrix']
    ids=e._source._backend.CARD_IDS
    card=augment.event.current_deck(e);r=SimpleNamespace(raw=e._raw,cards=card,rng=augment.event.effects.reader().streams(e._source._env)[1],required=2)
    seen=set()
    for line in gzip.decompress(table.read_bytes()).decode().splitlines():
        x=line.split('\t');pos=tuple(map(int,x[0].split(',')));assert len(set(pos))==2 and all(p in q['physical'] for p in pos) and pos not in seen;seen.add(pos)
        assert augment.rules.settle(e,r,pos);after,stats,held,rng=augment.rules.expected(e,r,pos)
        assert [(ids[k-1],up) for k,up,_,_ in after[-2:]]==[(x[1],int(x[2])),(x[3],int(x[4]))] and rng==tuple(map(int,x[5:8]))
    assert len(seen)==len(q['physical'])*(len(q['physical'])-1)
    source.files.write(source.HERE/'AUGMENT_PAIRED.json',dict(signature=edition.interface_signature().state_sha256,branches=branches,physical=q['physical'],ordered_pairs=len(seen),matrix=source.files.sha(table)))
    print(len(seen),sum(len(b['frames']) for b in branches.values()),flush=True)
if __name__=='__main__':run()
