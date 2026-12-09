"""Compare retail card UUID menus and each UI input on the public Gym; reproduce every ordered original RNG triple."""
from pathlib import Path
import gzip,json,sys
from . import astro_edition as edition,astro,source
from ..registered_wheel_removal.source import current
from ..following_combat.capture import legal

def run(i):
    c=source.files.read(source.HERE/f'CASE_{i}.json');job=c['job'];proc=job['process_rng']
    variants={4760:('colored','reverse'),9734:('bottled','consume-bottle'),9980:('keep','discard')}[i];results={}
    for mode in variants:
        p=source.HERE/f'ASTRO_{i}_{mode}.json';retail=source.files.read(p);grid=retail['physical_positions']
        gym=edition.SilentA20(process_master='retail-astrolabe');gym.reset(seed=job['seed'],options={'process_words':proc['initial_words'],'shop_pitch':proc['shop_pitch']})
        def apply(a):
            b=gym.frame;assert gym.action_masks()[a];o,_,t,tr,inf=gym.step(a);f=gym.frame
            assert not t and not tr and tuple(o)==f.state.vector and not edition.checks.audit_frame(f) and not edition.checks.audit_transition(b,a,f)
        for a in c['prefix'][:-1]:apply(a)
        before=retail['rows'][0];snap=[]
        for row in retail['rows']:
            f=gym.frame;vec=f.state.vector;now=current(gym.engine,f);belt=[None if x[0]=='Potion Slot' else x[0] for x in row['belt']]
            assert now['belt']==belt and list(now['stats'][:4])==[row[k] for k in ('hp','max_hp','gold','floor')] and now['held']==row['relics']
            assert list(now['rng'])==row['rng'] and [x[:2] for x in now['master']]==[x[:2] for x in row['deck']]
            choices=set(legal(f));assert tuple(gym.action_masks())==f.supported_actions
            if 'bottle' in row:
                assert row['bottle']['flagged']==[j for j,x in enumerate(now['master']) if x[3]]
                idx=row['bottle']['pointer_index']
                assert (idx<0 and row['bottle']['pointer']==before['deck'][12][2]) or idx>=0 and row['deck'][idx][2]==row['bottle']['pointer']
            a=None;cmd=row.get('command')
            if row['screen']=='BOSS_REWARD':a=c['prefix'][-1]
            elif row['screen']=='GRID':
                assert row['shown']==grid and list(vec[2684:2684+len(grid)])==[203+j for j in grid]
                assert vec[28]==len(row['selected'])
                for slot,pos in enumerate(grid):
                    assert vec[325+6*slot]==(pos in row['selected']) and vec[326+6*slot]==(row['selected'].index(pos)+1 if pos in row['selected'] else 0)
                assert choices==set(range(110,110+len(grid)))|{105+j for j,x in enumerate(row['belt']) if x[2]}
                assert 'cancel' not in row['rights'] and 'confirm' not in row['rights']
                if cmd.startswith('choose '):a=110+grid.index(row['chose'])
                else:assert cmd=='potion discard 0';a=105
            else:assert row['screen'] in ('NONE','CHEST') and cmd is None and 171 in choices
            snap.append(dict(screen=row['screen'],action=a,selected=row['selected'],menu=sorted(choices)))
            if a is not None:apply(a)
        gym.close();results[mode]=dict(original=source.files.sha(p),frames=snap)
    matrix=source.HERE/f'ASTRO_{i}_MATRIX.tsv.gz';z=source.files.read(source.HERE/f'ASTRO_{i}_{variants[0]}.json')
    assert source.files.sha(matrix)==z['matrix_sha256'];v=source.files.read(source.HERE/f'POSITION_{i}.json')['before'];seen=set()
    for line in gzip.decompress(matrix.read_bytes()).decode().splitlines():
        parts=line.split('\t');order=tuple(map(int,parts[0].split(',')));assert len(set(order))==3 and all(p in grid for p in order) and order not in seen
        seen.add(order);new,rng=astro.expected([v['master'][j][0] for j in order],v['rng'])
        assert new==[(parts[j],int(parts[j+1])) for j in (1,3,5)] and tuple(map(int,parts[7:10]))==rng
    count=len(grid);assert len(seen)==count*(count-1)*(count-2) and z['triples']==len(seen)
    source.files.write(source.HERE/f'ASTRO_PAIRED_{i}.json',dict(index=i,signature=edition.interface_signature().state_sha256,case=source.files.sha(source.HERE/f'CASE_{i}.json'),pairs=results,physical=grid,matrix=source.files.sha(matrix),ordered_triples=len(seen)))
    print(i,len(seen),sum(len(v['frames']) for v in results.values()),flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else (4760,9734,9980):run(i)
