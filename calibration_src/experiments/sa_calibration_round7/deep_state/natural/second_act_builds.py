from .run import HERE,read,write,replay,follow
from .public_deep import choose_rooms
from ..gremlin_leader.verify import step
from ... import city_claims as ed
from ...episode import option_row
from silent_env.observation import schema

def run(source_name):
    q=read(HERE/source_name);seed=q['seed'];line=q['actions']
    home=HERE/f'builds-{seed}';home.mkdir(exist_ok=True);rows=[]
    e=ed.make_engine();s=ed.make_session(e);f=s.reset(seed,ascension=20,final_act=True)
    positions=[];lookup={v+1:k for k,v in schema()['enums']['RelicId'].items()}
    for i,a in enumerate(line):
        if f.page=='BOSS_RELIC_PICKER':
            for aid,b in enumerate(f.supported_actions):
                row=option_row(f.state.vector,aid)
                if b and row and row[0]==2:
                    positions.append((i,aid,lookup[row[1]]))
            break
        if f.page=='BOSS_CHEST_ROOM' and a==171 and i< len(line)-1:positions.append((i,171,'NO_BOSS_RELIC'))
        f=step(s,f,a)
    if not positions:raise ValueError('No boss relic candidates')
    for width,flavor in ((76,52),(118,63),(146,62)):
        for index,a,book in positions:
            prefix=line[:index]+[a]
            out=follow(seed,-width,0,flavor=flavor,edition=ed,explicit_actions=prefix,defensive=True,
                       commit_choices=True,boss_style=6,planned_rooms=choose_rooms('boss_swap' if flavor%2 else 'early_fights') if flavor>=60 else None)
            out['independent_replay']=replay(out);write(home/f'{book}-{width}.json',out)
            row=dict(name=book,width=width,flavor=flavor,peak=out['peak'],end=out['end']['scene'],hp=out['end']['hp'],reason=out['reason'],steps=len(out['actions']))
            rows.append(row);write(home/'RESULT.json',rows);print(row,flush=True)
            if out['peak']>33:return
if __name__=='__main__':
    import sys
    run(sys.argv[1])
